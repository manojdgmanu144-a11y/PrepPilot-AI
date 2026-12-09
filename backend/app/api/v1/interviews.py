"""
Interview session API routes — Phase 5.

POST  /interviews/start
GET   /interviews/{session_id}
POST  /interviews/{session_id}/answer
POST  /interviews/{session_id}/next
POST  /interviews/{session_id}/complete
"""
from __future__ import annotations
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import DBSession
from app.schemas.interview_schemas import (
    InterviewStartRequest,
    SessionStateResponse,
    QuestionOut,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    EvaluationOut,
    InterviewResultsResponse,
)
from app.services.interview_service import (
    start_interview,
    get_session_state,
    submit_answer,
    complete_interview,
)
from app.crud.crud_interview import get_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/interviews", tags=["interviews"])


def _parse_json_list(raw: str | None) -> list:
    if not raw:
        return []
    try:
        result = json.loads(raw)
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _eval_to_out(evaluation, mock_mode: bool = False) -> EvaluationOut:
    """Convert an Evaluation ORM object to EvaluationOut schema."""
    return EvaluationOut(
        id=evaluation.id,
        question_text=evaluation.question_text,
        candidate_answer=evaluation.candidate_answer,
        score_technical=evaluation.score_technical,
        score_relevance=evaluation.score_relevance,
        score_understanding=evaluation.score_understanding,
        score_completeness=evaluation.score_completeness,
        score_communication=evaluation.score_communication,
        overall_score=evaluation.overall_score,
        strengths=_parse_json_list(evaluation.strengths),
        weaknesses=_parse_json_list(evaluation.weaknesses),
        missing_concepts=_parse_json_list(evaluation.missing_concepts),
        better_answer=evaluation.better_answer,
        verdict=evaluation.verdict,
        mock_mode=mock_mode,
    )


def _question_to_out(question) -> QuestionOut:
    """Convert a Question ORM object to QuestionOut schema."""
    return QuestionOut(
        id=question.id,
        question_text=question.question_text,
        question_type=question.question_type.value
        if hasattr(question.question_type, "value")
        else question.question_type,
        difficulty=question.difficulty.value
        if hasattr(question.difficulty, "value")
        else question.difficulty,
        target_role=question.target_role,
        topic=question.topic,
        sample_answer=question.sample_answer,
        tips=question.tips,
        key_points=_parse_json_list(question.key_points_json),
        order_index=question.order_index,
        is_answered=question.is_answered,
    )


def _build_state(data: dict) -> SessionStateResponse:
    session = data["session"]
    cq = data.get("current_question")
    return SessionStateResponse(
        session_id=session.id,
        status=session.status.value
        if hasattr(session.status, "value")
        else session.status,
        target_role=session.target_role,
        experience_level=session.experience_level,
        question_type=session.question_type,
        difficulty=session.difficulty,
        total_questions=session.total_questions,
        answered_questions=session.answered_questions,
        current_question_index=session.current_question_index,
        average_score=session.average_score,
        current_question=_question_to_out(cq) if cq else None,
        mock_mode=data.get("mock_mode", False),
    )


# ── POST /interviews/start ────────────────────────────────────────────────────

@router.post("/start", response_model=SessionStateResponse, status_code=status.HTTP_201_CREATED)
async def start_interview_session(
    payload: InterviewStartRequest,
    db: DBSession,
):
    """
    Create a new interview session, generate all questions via RAG+Granite,
    and return the first question ready for answering.
    """
    try:
        data = await start_interview(
            db,
            profile_id=payload.profile_id,
            target_role=payload.target_role,
            experience_level=payload.experience_level,
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            num_questions=payload.num_questions,
            topic_hint=payload.topic_hint,
        )
        await db.commit()
        return _build_state(data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error("start_interview error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to start interview: {exc}")


# ── GET /interviews/{session_id} ──────────────────────────────────────────────

@router.get("/{session_id}", response_model=SessionStateResponse)
async def get_interview_state(session_id: int, db: DBSession):
    """Return the current state of an interview session."""
    try:
        data = await get_session_state(db, session_id)
        return _build_state(data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── POST /interviews/{session_id}/answer ──────────────────────────────────────

@router.post("/{session_id}/answer", response_model=SubmitAnswerResponse)
async def submit_interview_answer(
    session_id: int,
    payload: SubmitAnswerRequest,
    db: DBSession,
):
    """
    Submit an answer to the current question. Returns detailed evaluation feedback.
    """
    # Guard: session must exist and be in progress
    session = await get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found.")

    try:
        result = await submit_answer(
            db,
            session_id=session_id,
            answer_text=payload.answer,
        )
        await db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("submit_answer error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {exc}")

    evaluation_out = _eval_to_out(
        result["evaluation"],
        mock_mode=result.get("mock_mode", False),
    )
    return SubmitAnswerResponse(
        evaluation=evaluation_out,
        session_id=session_id,
        answered_questions=result["session"].answered_questions,
        total_questions=result["session"].total_questions,
        is_complete=result["is_complete"],
    )


# ── POST /interviews/{session_id}/next ────────────────────────────────────────

@router.post("/{session_id}/next", response_model=SessionStateResponse)
async def get_next_question(session_id: int, db: DBSession):
    """
    Return the state after advancing to the next question.
    If the interview is complete, returns status=completed with no current_question.
    """
    try:
        data = await get_session_state(db, session_id)
        return _build_state(data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── POST /interviews/{session_id}/complete ────────────────────────────────────

@router.post("/{session_id}/complete", response_model=InterviewResultsResponse)
async def complete_interview_session(session_id: int, db: DBSession):
    """
    Mark the interview as completed and return full results with all evaluations.
    """
    try:
        data = await complete_interview(db, session_id)
        await db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error("complete_interview error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Could not complete interview: {exc}")

    session = data["session"]
    evaluations_out = [
        _eval_to_out(e, mock_mode=data.get("mock_mode", False))
        for e in data["evaluations"]
    ]
    return InterviewResultsResponse(
        session_id=session.id,
        status=session.status.value
        if hasattr(session.status, "value")
        else session.status,
        target_role=session.target_role,
        experience_level=session.experience_level,
        total_questions=session.total_questions,
        answered_questions=session.answered_questions,
        average_score=data["average_score"],
        evaluations=evaluations_out,
        overall_verdict=data["overall_verdict"],
        mock_mode=data.get("mock_mode", False),
    )
