"""Business logic for quiz creation, taking, grading, and attempt history."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import LMSException, NotFoundError, PermissionDeniedError
from backend.schemas.quiz import (
    QuestionPublicResponse,
    QuizAnswerResultResponse,
    QuizAttemptResponse,
    QuizCreateRequest,
    QuizDetailResponse,
    QuizSubmitRequest,
    QuizSummaryResponse,
)
from backend.services.course_service import (
    ensure_course_owner_or_admin,
    get_course_or_404,
)
from backend.services.lesson_service import get_lesson_or_404
from models import (
    Enrollment,
    Question,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    User,
    utc_now,
)


def _get_quiz_or_404(db: Session, quiz_id: int) -> Quiz:
    stmt = (
        select(Quiz)
        .options(joinedload(Quiz.questions), joinedload(Quiz.course))
        .where(Quiz.id == quiz_id)
    )
    quiz = db.scalars(stmt).unique().first()
    if quiz is None:
        raise NotFoundError("Quiz not found.")
    return quiz


def _ensure_user_can_access_quiz(db: Session, quiz: Quiz, user: User) -> bool:
    """Return True if user is privileged (admin or owning instructor), else validate enrollment."""
    course = quiz.course or get_course_or_404(db, quiz.course_id)
    if user.role == "admin":
        return True
    if user.role == "instructor" and course.instructor_id == user.id:
        return True
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.id,
            Enrollment.course_id == course.id,
            Enrollment.status == "active",
        )
    )
    if enrollment is None:
        raise PermissionDeniedError("You must be enrolled in this course to access its quizzes.")
    return False


def create_quiz(
    db: Session,
    data: QuizCreateRequest,
    current_user: User,
) -> QuizDetailResponse:
    """Create a quiz with validated questions (owning instructor or admin)."""
    course = get_course_or_404(db, data.course_id)
    ensure_course_owner_or_admin(course, current_user)

    if data.lesson_id is not None:
        lesson = get_lesson_or_404(db, data.lesson_id)
        if lesson.course_id != course.id:
            raise LMSException(
                "Selected lesson does not belong to the specified course.",
                status_code=400,
                error_code="LESSON_COURSE_MISMATCH",
            )

    quiz = Quiz(
        course_id=course.id,
        lesson_id=data.lesson_id,
        title=data.title.strip(),
        created_by=current_user.id,
        is_ai_generated=data.is_ai_generated,
    )
    db.add(quiz)
    db.flush()

    for q in data.questions:
        question = Question(
            quiz_id=quiz.id,
            question_text=q.question_text.strip(),
            question_type=q.question_type,
            options_json=json.dumps([opt.strip() for opt in q.options], ensure_ascii=False),
            correct_answer=str(q.correct_answer),
            explanation=q.explanation.strip(),
            points=q.points,
        )
        db.add(question)

    db.commit()
    return get_quiz_detail(db, quiz.id, current_user)


def list_course_quizzes(
    db: Session,
    course_id: int,
    current_user: User,
) -> list[QuizSummaryResponse]:
    """List quizzes belonging to a course for enrolled students, owning instructor, or admin."""
    course = get_course_or_404(db, course_id)
    if current_user.role != "admin" and not (
        current_user.role == "instructor" and course.instructor_id == current_user.id
    ):
        enrolled = db.scalar(
            select(Enrollment.id).where(
                Enrollment.user_id == current_user.id,
                Enrollment.course_id == course_id,
                Enrollment.status == "active",
            )
        )
        if enrolled is None:
            raise PermissionDeniedError("Enroll in this course to view its quizzes.")

    stmt = (
        select(Quiz)
        .options(joinedload(Quiz.questions))
        .where(Quiz.course_id == course_id)
        .order_by(Quiz.created_at.desc())
    )
    quizzes = list(db.scalars(stmt).unique().all())
    return [
        QuizSummaryResponse(
            id=q.id,
            course_id=q.course_id,
            lesson_id=q.lesson_id,
            title=q.title,
            created_by=q.created_by,
            is_ai_generated=q.is_ai_generated,
            question_count=len(q.questions),
            created_at=q.created_at,
        )
        for q in quizzes
    ]


def get_quiz_detail(
    db: Session,
    quiz_id: int,
    current_user: User,
) -> QuizDetailResponse:
    """Fetch quiz details; hide answer keys from students taking the quiz."""
    quiz = _get_quiz_or_404(db, quiz_id)
    is_privileged = _ensure_user_can_access_quiz(db, quiz, current_user)

    questions_out: list[QuestionPublicResponse] = []
    for q in sorted(quiz.questions, key=lambda item: item.id):
        options = json.loads(q.options_json or "[]")
        questions_out.append(
            QuestionPublicResponse(
                id=q.id,
                question_text=q.question_text,
                question_type=q.question_type,
                options=options,
                points=q.points,
                correct_answer=int(q.correct_answer) if is_privileged else None,
                explanation=q.explanation if is_privileged else None,
            )
        )

    return QuizDetailResponse(
        id=quiz.id,
        course_id=quiz.course_id,
        lesson_id=quiz.lesson_id,
        title=quiz.title,
        created_by=quiz.created_by,
        is_ai_generated=quiz.is_ai_generated,
        question_count=len(questions_out),
        created_at=quiz.created_at,
        questions=questions_out,
    )


def _serialize_attempt(attempt: QuizAttempt) -> QuizAttemptResponse:
    quiz = attempt.quiz
    user = attempt.user
    max_score = attempt.max_score or 0.0
    percentage = round((attempt.score / max_score) * 100.0, 2) if max_score > 0 else 0.0

    answer_items: list[QuizAnswerResultResponse] = []
    for ans in sorted(attempt.answers, key=lambda item: item.question_id):
        q = ans.question
        options = json.loads(q.options_json or "[]") if q else []
        try:
            student_idx = int(ans.student_answer)
        except (TypeError, ValueError):
            student_idx = -1
        try:
            correct_idx = int(q.correct_answer) if q else -1
        except (TypeError, ValueError):
            correct_idx = -1

        answer_items.append(
            QuizAnswerResultResponse(
                question_id=ans.question_id,
                question_text=q.question_text if q else "",
                options=options,
                student_answer=student_idx,
                correct_answer=correct_idx,
                is_correct=ans.is_correct,
                earned_points=ans.earned_points,
                max_points=q.points if q else 0.0,
                explanation=q.explanation if q else "",
                ai_feedback=ans.ai_feedback,
            )
        )

    return QuizAttemptResponse(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        quiz_title=quiz.title if quiz else "",
        course_id=quiz.course_id if quiz else 0,
        user_id=attempt.user_id,
        user_name=user.full_name if user else "",
        score=round(attempt.score, 2),
        max_score=round(max_score, 2),
        percentage=percentage,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        answers=answer_items,
    )


def submit_quiz(
    db: Session,
    quiz_id: int,
    data: QuizSubmitRequest,
    current_user: User,
) -> QuizAttemptResponse:
    """Grade a quiz submission and persist the attempt + answers."""
    quiz = _get_quiz_or_404(db, quiz_id)
    _ensure_user_can_access_quiz(db, quiz, current_user)

    if not quiz.questions:
        raise LMSException(
            "This quiz has no questions.",
            status_code=400,
            error_code="EMPTY_QUIZ",
        )

    question_map = {q.id: q for q in quiz.questions}
    submitted_map: dict[int, int] = {}
    for item in data.answers:
        if item.question_id not in question_map:
            raise LMSException(
                f"Question {item.question_id} does not belong to this quiz.",
                status_code=400,
                error_code="INVALID_QUESTION_ID",
            )
        submitted_map[item.question_id] = item.selected_option

    max_score = sum(q.points for q in quiz.questions)
    total_score = 0.0

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=current_user.id,
        score=0.0,
        max_score=max_score,
        started_at=utc_now(),
        completed_at=utc_now(),
    )
    db.add(attempt)
    db.flush()

    for q in sorted(quiz.questions, key=lambda item: item.id):
        options = json.loads(q.options_json or "[]")
        selected = submitted_map.get(q.id, -1)
        if selected != -1 and (selected < 0 or selected >= len(options)):
            raise LMSException(
                f"Selected option out of range for question {q.id}.",
                status_code=400,
                error_code="INVALID_OPTION_INDEX",
            )
        is_correct = str(selected) == str(q.correct_answer)
        earned = q.points if is_correct else 0.0
        total_score += earned

        db.add(
            QuizAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                student_answer=str(selected),
                is_correct=is_correct,
                earned_points=earned,
            )
        )

    attempt.score = total_score
    db.add(attempt)
    db.commit()

    loaded = db.scalars(
        select(QuizAttempt)
        .options(
            joinedload(QuizAttempt.quiz),
            joinedload(QuizAttempt.user),
            joinedload(QuizAttempt.answers).joinedload(QuizAnswer.question),
        )
        .where(QuizAttempt.id == attempt.id)
    ).unique().first()
    return _serialize_attempt(loaded or attempt)


def get_quiz_results(
    db: Session,
    quiz_id: int,
    current_user: User,
) -> list[QuizAttemptResponse]:
    """Return quiz attempts: students see only their own; owning instructor/admin see all."""
    quiz = _get_quiz_or_404(db, quiz_id)
    is_privileged = _ensure_user_can_access_quiz(db, quiz, current_user)

    stmt = (
        select(QuizAttempt)
        .options(
            joinedload(QuizAttempt.quiz),
            joinedload(QuizAttempt.user),
            joinedload(QuizAttempt.answers).joinedload(QuizAnswer.question),
        )
        .where(QuizAttempt.quiz_id == quiz.id)
        .order_by(QuizAttempt.completed_at.desc())
    )
    if not is_privileged:
        stmt = stmt.where(QuizAttempt.user_id == current_user.id)

    attempts = list(db.scalars(stmt).unique().all())
    return [_serialize_attempt(a) for a in attempts]


def list_my_attempts(
    db: Session,
    current_user: User,
) -> list[QuizAttemptResponse]:
    """Return all quiz attempts belonging exclusively to the current user."""
    stmt = (
        select(QuizAttempt)
        .options(
            joinedload(QuizAttempt.quiz),
            joinedload(QuizAttempt.user),
            joinedload(QuizAttempt.answers).joinedload(QuizAnswer.question),
        )
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.completed_at.desc())
    )
    attempts = list(db.scalars(stmt).unique().all())
    return [_serialize_attempt(a) for a in attempts]
