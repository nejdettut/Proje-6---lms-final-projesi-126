"""Seed realistic demo data (admin, instructor, student, courses, lessons, quizzes)."""

from __future__ import annotations

import json
import os
import secrets
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from backend.core.security import hash_password  # noqa: E402
from database import SessionLocal, init_db  # noqa: E402
from models import (  # noqa: E402
    Course,
    Enrollment,
    Lesson,
    LessonProgress,
    Question,
    Quiz,
    User,
    utc_now,
)


def seed() -> None:
    """Populate idempotent demo data for local testing and demonstrations."""
    init_db()
    db = SessionLocal()
    try:
        def get_or_create_user(full_name: str, email: str, password: str, role: str) -> User:
            existing = db.scalar(select(User).where(User.email == email))
            if existing is not None:
                return existing
            user = User(
                full_name=full_name,
                email=email,
                password_hash=hash_password(password),
                role=role,
                is_active=True,
            )
            db.add(user)
            db.flush()
            return user

        # Vercel (herkese açık) ortamda, SEED_ADMIN_PASSWORD verilmemişse admin
        # şifresi rastgele üretilir ve hiçbir yerde gösterilmez.
        admin_password = os.getenv("SEED_ADMIN_PASSWORD") or (
            secrets.token_urlsafe(24) if os.getenv("VERCEL") else "Admin123!"
        )
        admin = get_or_create_user("Sistem Yöneticisi", "admin@lms.com", admin_password, "admin")
        instructor = get_or_create_user(
            "Dr. Ayşe Yılmaz", "instructor@lms.com", "Instructor123!", "instructor"
        )
        student = get_or_create_user(
            "Mehmet Demir", "student@lms.com", "Student123!", "student"
        )

        # Demo Course 1: Python Fundamentals
        py_course = db.scalar(
            select(Course).where(Course.title == "Python ile Modern Programlama")
        )
        if py_course is None:
            py_course = Course(
                title="Python ile Modern Programlama",
                description=(
                    "Değişkenler, kontrol akışı, fonksiyonlar, nesne yönelimli programlama "
                    "ve temiz kod pratiklerini sıfırdan uygulamalı olarak öğrenin."
                ),
                category="Yazılım Geliştirme",
                level="beginner",
                instructor_id=instructor.id,
                thumbnail_url="https://images.unsplash.com/photo-1526379095098-d400fd0bf935?w=800",
                status="published",
            )
            db.add(py_course)
            db.flush()

            l1 = Lesson(
                course_id=py_course.id,
                title="1. Python Değişkenler ve Veri Tipleri",
                content=(
                    "Python'da değişkenler verileri bellekte saklamak için kullanılır ve dinamik "
                    "tiplidir. Temel veri tipleri: int (tam sayılar), float (ondalıklı sayılar), "
                    "str (metinler) ve bool (True/False). Değişken tanımlarken tür belirtmek "
                    "zorunlu değildir; ancak okunabilirlik için type hint kullanımı önerilir.\n\n"
                    "Örnek:\n"
                    "isim: str = 'Ayşe'\n"
                    "yas: int = 25\n"
                    "ortalama: float = 89.5\n"
                    "aktif: bool = True"
                ),
                position=1,
                is_published=True,
            )
            l2 = Lesson(
                course_id=py_course.id,
                title="2. Listeler, Sözlükler ve Döngüler",
                content=(
                    "Listeler köşeli parantez [] ile tanımlanır ve sıralı, değiştirilebilir "
                    "koleksiyonlardır. Sözlükler (dict) süslü parantez {} ile anahtar-değer "
                    "çiftleri saklar. For döngüsü bir koleksiyon üzerinde yineleme yapmak için, "
                    "while döngüsü ise belirli bir koşul doğru olduğu sürece çalışmak için "
                    "kullanılır."
                ),
                position=2,
                is_published=True,
            )
            l3 = Lesson(
                course_id=py_course.id,
                title="3. Fonksiyonlar ve Modüler Kod Tasarımı",
                content=(
                    "Fonksiyonlar def anahtar kelimesi ile tanımlanır ve tekrar kullanılabilir "
                    "kod blokları oluşturur. Her fonksiyonun tek bir sorumluluğu olmalı, açık "
                    "parametre ve dönüş tipleri (type hints) ile belgelenmelidir."
                ),
                position=3,
                is_published=True,
            )
            db.add_all([l1, l2, l3])
            db.flush()

            quiz = Quiz(
                course_id=py_course.id,
                lesson_id=l2.id,
                title="Python Temelleri Değerlendirme Quizi",
                created_by=instructor.id,
                is_ai_generated=False,
            )
            db.add(quiz)
            db.flush()

            db.add_all(
                [
                    Question(
                        quiz_id=quiz.id,
                        question_text="Python'da liste hangi sembolle tanımlanır?",
                        question_type="multiple_choice",
                        options_json=json.dumps(["{}", "[]", "()", "<>"], ensure_ascii=False),
                        correct_answer="1",
                        explanation="Python listeleri köşeli parantez [] ile tanımlanır.",
                        points=10.0,
                    ),
                    Question(
                        quiz_id=quiz.id,
                        question_text="Aşağıdakilerden hangisi Python'da temel bir veri tipi değildir?",
                        question_type="multiple_choice",
                        options_json=json.dumps(["int", "float", "str", "char"], ensure_ascii=False),
                        correct_answer="3",
                        explanation="Python'da ayrı bir char tipi yoktur; tek karakterler de str tipindedir.",
                        points=10.0,
                    ),
                    Question(
                        quiz_id=quiz.id,
                        question_text="Bir koşul doğru olduğu sürece çalışan döngü hangisidir?",
                        question_type="multiple_choice",
                        options_json=json.dumps(["for", "while", "if", "def"], ensure_ascii=False),
                        correct_answer="1",
                        explanation="while döngüsü belirtilen koşul True olduğu sürece çalışır.",
                        points=10.0,
                    ),
                ]
            )

            # Enroll demo student and mark Lesson 1 complete
            db.add(Enrollment(user_id=student.id, course_id=py_course.id, status="active"))
            db.add(
                LessonProgress(
                    user_id=student.id,
                    lesson_id=l1.id,
                    is_completed=True,
                    completed_at=utc_now(),
                )
            )

        # Demo Course 2: FastAPI & AI Systems
        ai_course = db.scalar(
            select(Course).where(Course.title == "FastAPI ve Yapay Zeka Mühendisliği")
        )
        if ai_course is None:
            ai_course = Course(
                title="FastAPI ve Yapay Zeka Mühendisliği",
                description=(
                    "Modern REST API geliştirme, Pydantic veri doğrulama, JWT kimlik doğrulama "
                    "ve LLM API (Gemini & Groq) entegrasyonu ile üretime hazır uygulamalar."
                ),
                category="Yapay Zeka",
                level="intermediate",
                instructor_id=instructor.id,
                thumbnail_url="https://images.unsplash.com/photo-1677442136019-21780ecad995?w=800",
                status="published",
            )
            db.add(ai_course)
            db.flush()

            db.add_all(
                [
                    Lesson(
                        course_id=ai_course.id,
                        title="1. FastAPI Katmanlı Mimari ve Pydantic",
                        content=(
                            "FastAPI, Python type hints ve Pydantic kullanarak yüksek performanslı "
                            "REST API'ler oluşturmanızı sağlar. Route katmanı yalnızca HTTP istek "
                            "ve yanıtlarını yönetmeli, iş mantığı servis katmanında tutulmalıdır."
                        ),
                        position=1,
                        is_published=True,
                    ),
                    Lesson(
                        course_id=ai_course.id,
                        title="2. Prompt Engineering ve Provider Pattern",
                        content=(
                            "LLM entegrasyonlarında Provider Pattern kullanmak, Gemini ve Groq "
                            "gibi sağlayıcılar arasında kod değiştirmeden geçiş yapmayı sağlar. "
                            "Yapılandırılmış JSON çıktıları mutlaka Pydantic şemalarıyla doğrulanmalıdır."
                        ),
                        position=2,
                        is_published=True,
                    ),
                ]
            )

        db.commit()
        print("Demo seed data created successfully.")
        print(f"  Admin:      {admin.email}")
        print(f"  Instructor: {instructor.email} / Instructor123!")
        print(f"  Student:    {student.email} / Student123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
