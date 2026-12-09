"""
Interview orchestration service.

Workflow per session:
1. start_interview() — generate all questions upfront via RAG+Granite, save to DB,
   return first question. Generating all questions at once avoids per-question latency
   during the session.
2. get_current_question() — look up the question at current_question_index.
3. submit_answer() — evaluate via Granite, save Evaluation, advance index.
4. get_next_question() — return next Question object.
5. complete_interview() — mark session COMPLETED, compute average score.
"""
from __future__ import annotations
import json
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.session import SessionStatus
from app.crud.crud_interview import (
    create_session,
    get_session,
    update_session_progress,
    bulk_create_questions,
    get_questions_for_session,
    mark_question_answered,
    create_evaluation,
    get_evaluations_for_session,
)
from app.crud.crud_user import get_user_by_id
from app.services.question_service import generate_questions
from app.services.evaluation_service import evaluate_answer

logger = logging.getLogger(__name__)
settings = get_settings()


def _parse_json_list(raw: str | None) -> list:
    if not raw:
        return []
    try:
        result = json.loads(raw)
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _compute_overall_verdict(avg: float) -> str:
    if avg >= 8.0:
        return "excellent"
    if avg >= 6.0:
        return "good"
    if avg >= 4.0:
        return "needs_improvement"
    return "incomplete"


# ── Start session ─────────────────────────────────────────────────────────────

async def start_interview(
    db: AsyncSession,
    *,
    profile_id: int,
    target_role: str,
    experience_level: str,
    question_type: str,
    difficulty: str,
    num_questions: int,
    topic_hint: str | None,
) -> dict[str, Any]:
    """
    Create a new interview session, generate all questions upfront, and return session state.
    """
    # Verify profile
    user = await get_user_by_id(db, profile_id)
    if not user:
        raise ValueError(f"Profile {profile_id} not found.")

    # Create the session record
    session = await create_session(
        db,
        user_id=profile_id,
        target_role=target_role,
        experience_level=experience_level,
        question_type=question_type,
        difficulty=difficulty,
        total_questions=num_questions,
    )

    # Collect skills from profile
    skills: list[str] = []
    if user.skills:
        skills = [s.strip() for s in user.skills.split("|") if s.strip()]
    if user.programming_languages:
        skills += [l.strip() for l in user.programming_languages.split("|") if l.strip()]
    skills = skills[:12]

    # Generate questions via RAG + Granite
    gen_result = await generate_questions(
        target_role=target_role,
        experience_level=experience_level,
        question_type=question_type,
        skills=skills,
        num_questions=num_questions,
        topic_hint=topic_hint,
        use_rag=True,
    )

    q_dicts = gen_result["questions"]
    for qd in q_dicts:
        qd["target_role"] = target_role

    questions = await bulk_create_questions(db, session.id, q_dicts)

    # Store ordered question IDs
    q_ids = [q.id for q in questions]
    session = await update_session_progress(
        db, session,
        answered_questions=0,
        current_question_index=0,
        question_ids_json=json.dumps(q_ids),
    )

    return {
        "session": session,
        "questions": questions,
        "current_question": questions[0] if questions else None,
        "mock_mode": gen_result.get("mock_mode", settings.ai_mock_mode),
        "retrieval_grounded": gen_result.get("retrieval_grounded", False),
        "sources": gen_result.get("sources", []),
    }


# ── Get session state ─────────────────────────────────────────────────────────

async def get_session_state(
    db: AsyncSession, session_id: int
) -> dict[str, Any]:
    session = await get_session(db, session_id)
    if not session:
        raise ValueError(f"Session {session_id} not found.")

    questions = await get_questions_for_session(db, session_id)
    idx = session.current_question_index
    current_q = questions[idx] if idx < len(questions) else None

    return {
        "session": session,
        "questions": questions,
        "current_question": current_q,
        "mock_mode": settings.ai_mock_mode,
    }


# ── Submit answer ─────────────────────────────────────────────────────────────

async def submit_answer(
    db: AsyncSession,
    *,
    session_id: int,
    answer_text: str,
) -> dict[str, Any]:
    """
    Evaluate the answer to the current question, save it, and advance the session.
    """
    session = await get_session(db, session_id)
    if not session:
        raise ValueError(f"Session {session_id} not found.")
    if session.status != SessionStatus.IN_PROGRESS:
        raise ValueError(f"Session {session_id} is not in progress (status: {session.status.value}).")

    questions = await get_questions_for_session(db, session_id)
    idx = session.current_question_index

    if idx >= len(questions):
        raise ValueError("All questions have already been answered.")

    current_q = questions[idx]
    if current_q.is_answered:
        raise ValueError(f"Question {current_q.id} has already been answered.")

    # Evaluate the answer
    eval_result = await evaluate_answer(
        question=current_q.question_text,
        candidate_answer=answer_text,
        question_type=session.question_type,
        experience_level=session.experience_level,
        target_role=session.target_role,
    )

    # Persist evaluation
    evaluation = await create_evaluation(
        db,
        session_id=session_id,
        question_id=current_q.id,
        question_text=current_q.question_text,
        candidate_answer=answer_text,
        eval_result=eval_result,
        topic=current_q.topic,
        mock_mode=eval_result.get("mock_mode", False),
    )

    # Mark question as answered
    await mark_question_answered(db, current_q)

    # Advance index
    new_answered = session.answered_questions + 1
    new_idx = idx + 1
    is_complete = new_idx >= len(questions)

    # Compute running average score
    all_evals = await get_evaluations_for_session(db, session_id)
    scores = [e.overall_score for e in all_evals if e.overall_score is not None]
    avg = round(sum(scores) / len(scores), 2) if scores else None

    new_status = SessionStatus.COMPLETED if is_complete else SessionStatus.IN_PROGRESS
    session = await update_session_progress(
        db, session,
        answered_questions=new_answered,
        current_question_index=new_idx,
        average_score=avg,
        status=new_status,
    )

    return {
        "evaluation": evaluation,
        "session": session,
        "is_complete": is_complete,
        "mock_mode": eval_result.get("mock_mode", settings.ai_mock_mode),
    }


# ── Complete session ──────────────────────────────────────────────────────────

async def complete_interview(
    db: AsyncSession, session_id: int
) -> dict[str, Any]:
    session = await get_session(db, session_id)
    if not session:
        raise ValueError(f"Session {session_id} not found.")

    evaluations = await get_evaluations_for_session(db, session_id)
    scores = [e.overall_score for e in evaluations if e.overall_score is not None]
    avg = round(sum(scores) / len(scores), 2) if scores else None

    session = await update_session_progress(
        db, session,
        answered_questions=session.answered_questions,
        current_question_index=session.current_question_index,
        average_score=avg,
        status=SessionStatus.COMPLETED,
    )

    verdict = _compute_overall_verdict(avg or 0.0)

    return {
        "session": session,
        "evaluations": evaluations,
        "average_score": avg,
        "overall_verdict": verdict,
        "mock_mode": settings.ai_mock_mode,
    }
