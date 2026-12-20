"""Interactive quiz taking and result breakdown component."""

from __future__ import annotations

from typing import Any

import streamlit as st


def render_quiz_form(quiz: dict[str, Any]) -> list[dict[str, int]] | None:
    """Render multiple-choice quiz questions and return submitted answers when submitted."""
    st.subheader(quiz["title"])
    questions = quiz.get("questions", [])
    st.caption(f"Toplam {len(questions)} soru")

    with st.form(key=f"quiz_form_{quiz['id']}"):
        selections: dict[int, int] = {}
        for idx, q in enumerate(questions, start=1):
            st.markdown(f"**{idx}. {q['question_text']}** *(Puan: {q['points']})*")
            options = q.get("options", [])
            choice = st.radio(
                label=f"Soru {idx} seçenekleri",
                options=list(range(len(options))),
                format_func=lambda i, opts=options: f"{chr(65 + i)}) {opts[i]}",
                key=f"q_{quiz['id']}_{q['id']}",
                label_visibility="collapsed",
            )
            selections[q["id"]] = int(choice)
            st.divider()

        submitted = st.form_submit_button("Cevapları Gönder", type="primary", use_container_width=True)
        if submitted:
            return [
                {"question_id": q_id, "selected_option": opt_idx}
                for q_id, opt_idx in selections.items()
            ]
    return None


def render_quiz_result(attempt: dict[str, Any]) -> None:
    """Render graded quiz attempt summary and per-question explanations."""
    pct = attempt.get("percentage", 0.0)
    if pct >= 70:
        st.success(f"Tebrikler! Puanınız: **{attempt['score']} / {attempt['max_score']}** (%{pct:.1f})")
    elif pct >= 40:
        st.warning(f"Puanınız: **{attempt['score']} / {attempt['max_score']}** (%{pct:.1f})")
    else:
        st.error(f"Puanınız: **{attempt['score']} / {attempt['max_score']}** (%{pct:.1f})")

    for idx, ans in enumerate(attempt.get("answers", []), start=1):
        icon = "✅" if ans["is_correct"] else "❌"
        opts = ans.get("options", [])
        student_txt = opts[ans["student_answer"]] if 0 <= ans["student_answer"] < len(opts) else "Boş"
        correct_txt = opts[ans["correct_answer"]] if 0 <= ans["correct_answer"] < len(opts) else "-"
        with st.expander(f"{icon} Soru {idx}: {ans['question_text']} ({ans['earned_points']}/{ans['max_points']} puan)"):
            st.write(f"**Sizin cevabınız:** {student_txt}")
            st.write(f"**Doğru cevap:** {correct_txt}")
            if ans.get("explanation"):
                st.info(f"**Açıklama:** {ans['explanation']}")
