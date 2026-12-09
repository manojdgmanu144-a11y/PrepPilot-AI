"""
CRUD operations for interview sessions, questions, and evaluations.
Pure DB layer — no business logic or AI calls here.
"""
from __future__ import annotations
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import InterviewSession, SessionStatus
from app.models.question import Question, QuestionType, DifficultyLevel
from app.models.evaluation import Evaluation


# ── Session ───────────────────────────────────────────────────────────────────

async def create_session(
    db: AsyncSession,
    *,
    user_id: int,
    target_role: str,
    experience_level: str,
    question_type: str,
    difficulty: str,
    total_questions: int,
) -> InterviewSession:
    session = InterviewSession(
        user_id=user_id,
        target_role=target_role,
        experience_level=experience_level,
        question_type=question_type,
        difficulty=difficulty,
        total_questions=total_questions,
        answered_questions=0,
        current_question_index=0,
        status=SessionStatus.IN_PROGRESS,
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)
    return session


async def get_session(db: AsyncSession, session_id: int) -> InterviewSession | None:
    result = await db.execute(
        select(InterviewSession).where(InterviewSession.id == session_id)
    )
    return result.scalar_one_or_none()


async def get_sessions_for_user(db: AsyncSession, user_id: int) -> list[InterviewSession]:
    result = await db.execute(
        select(InterviewSession)
        .where(InterviewSession.user_id == user_id)
        .order_by(InterviewSession.created_at.desc())
    )
    return list(result.scalars().all())


async def update_session_progress(
    db: AsyncSession,
    session: InterviewSession,
    *,
    answered_questions: int,
    current_question_index: int,
    average_score: float | None = None,
    status: SessionStatus | None = None,
    question_ids_json: str | None = None,
) -> InterviewSession:
    session.answered_questions = answered_questions
    session.current_question_index = current_question_index
    if average_score is not None:
        session.average_score = average_score
    if status is not None:
        session.status = status
    if question_ids_json is not None:
        session.question_ids_json = question_ids_json
    await db.flush()
    await db.refresh(session)
    return session


# ── Questions ─────────────────────────────────────────────────────────────────

async def bulk_create_questions(
    db: AsyncSession, session_id: int, question_dicts: list[dict]
) -> list[Question]:
    questions = []
    for idx, q in enumerate(question_dicts):
        kp = q.get("key_points", [])
        obj = Question(
            session_id=session_id,
            question_text=q.get("question", "").strip(),
            question_type=QuestionType(q.get("category", "technical")),
            difficulty=DifficultyLevel(q.get("difficulty", "beginner")),
            target_role=q.get("target_role", ""),
            topic=q.get("topic"),
            sample_answer=q.get("sample_answer"),
            tips=q.get("tips"),
            key_points_json=json.dumps(kp) if kp else None,
            order_index=idx,
            is_answered=False,
        )
        db.add(obj)
        questions.append(obj)
    await db.flush()
    for q in questions:
        await db.refresh(q)
    return questions


async def get_question(db: AsyncSession, question_id: int) -> Question | None:
    result = await db.execute(select(Question).where(Question.id == question_id))
    return result.scalar_one_or_none()


async def get_questions_for_session(
    db: AsyncSession, session_id: int
) -> list[Question]:
    result = await db.execute(
        select(Question)
        .where(Question.session_id == session_id)
        .order_by(Question.order_index)
    )
    return list(result.scalars().all())


async def mark_question_answered(db: AsyncSession, question: Question) -> Question:
    question.is_answered = True
    await db.flush()
    await db.refresh(question)
    return question


# ── Evaluations ───────────────────────────────────────────────────────────────

async def create_evaluation(
    db: AsyncSession,
    *,
    session_id: int,
    question_id: int | None,
    question_text: str,
    candidate_answer: str,
    eval_result: dict,
    topic: str | None = None,
    mock_mode: bool = False,
) -> Evaluation:
    scores = eval_result.get("scores", {})
    evaluation = Evaluation(
        session_id=session_id,
        question_id=question_id,
        question_text=question_text,
        candidate_answer=candidate_answer,
        score_technical=scores.get("technical_correctness"),
        score_relevance=scores.get("relevance"),
        score_understanding=scores.get("conceptual_understanding"),
        score_completeness=scores.get("completeness"),
        score_communication=scores.get("communication_clarity"),
        overall_score=eval_result.get("overall_score"),
        feedback="\n".join(eval_result.get("strengths", [])),
        strengths=json.dumps(eval_result.get("strengths", [])),
        weaknesses=json.dumps(eval_result.get("weaknesses", [])),
        missing_concepts=json.dumps(eval_result.get("missing_concepts", [])),
        better_answer=eval_result.get("improved_answer"),
        verdict=eval_result.get("verdict"),
        topic=topic,
    )
    db.add(evaluation)
    await db.flush()
    await db.refresh(evaluation)
    return evaluation


async def get_evaluations_for_session(
    db: AsyncSession, session_id: int
) -> list[Evaluation]:
    result = await db.execute(
        select(Evaluation)
        .where(Evaluation.session_id == session_id)
        .order_by(Evaluation.created_at)
    )
    return list(result.scalars().all())
