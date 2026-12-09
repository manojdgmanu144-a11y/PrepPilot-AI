"""
Analytics service — computes performance data from real DB records.
All statistics are derived from the database; nothing is hardcoded.
"""
from __future__ import annotations
import json
from collections import defaultdict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import InterviewSession, SessionStatus
from app.models.evaluation import Evaluation
from app.models.user import User
from app.schemas.analytics_schemas import (
    DashboardStats,
    RecentSession,
    PerformanceData,
    ScorePoint,
    CategoryPerformance,
    DifficultyPerformance,
    TopicPerformance,
    SkillGapData,
    WeakTopic,
    InterviewHistory,
    HistoryItem,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _session_to_recent(s: InterviewSession) -> RecentSession:
    return RecentSession(
        session_id=s.id,
        target_role=s.target_role,
        experience_level=s.experience_level,
        question_type=s.question_type,
        difficulty=s.difficulty,
        total_questions=s.total_questions,
        answered_questions=s.answered_questions,
        average_score=s.average_score,
        status=s.status.value if hasattr(s.status, "value") else str(s.status),
        created_at=s.created_at.isoformat(),
    )


async def _get_all_sessions(db: AsyncSession, user_id: int) -> list[InterviewSession]:
    result = await db.execute(
        select(InterviewSession)
        .where(InterviewSession.user_id == user_id)
        .order_by(InterviewSession.created_at.desc())
    )
    return list(result.scalars().all())


async def _get_all_evaluations(
    db: AsyncSession, session_ids: list[int]
) -> list[Evaluation]:
    if not session_ids:
        return []
    result = await db.execute(
        select(Evaluation).where(Evaluation.session_id.in_(session_ids))
    )
    return list(result.scalars().all())


# ── Dashboard Stats ───────────────────────────────────────────────────────────

async def get_dashboard_stats(db: AsyncSession, user_id: int) -> DashboardStats:
    sessions = await _get_all_sessions(db, user_id)
    completed = [s for s in sessions if s.status == SessionStatus.COMPLETED]

    all_scores = [s.average_score for s in completed if s.average_score is not None]
    avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else None
    best_score = round(max(all_scores), 2) if all_scores else None

    total_answered = sum(s.answered_questions for s in sessions)

    # Category breakdown across all sessions
    category_breakdown: dict[str, int] = defaultdict(int)
    for s in sessions:
        category_breakdown[s.question_type] += s.answered_questions

    recent = sessions[:5]

    return DashboardStats(
        total_sessions=len(sessions),
        completed_sessions=len(completed),
        total_questions_answered=total_answered,
        average_score=avg_score,
        best_score=best_score,
        category_breakdown=dict(category_breakdown),
        recent_sessions=[_session_to_recent(s) for s in recent],
    )


# ── Performance Data ──────────────────────────────────────────────────────────

async def get_performance_data(db: AsyncSession, user_id: int) -> PerformanceData:
    sessions = await _get_all_sessions(db, user_id)
    completed = [s for s in sessions if s.status == SessionStatus.COMPLETED]
    session_ids = [s.id for s in sessions]
    evaluations = await _get_all_evaluations(db, session_ids)

    # Scores over time (completed sessions only, chronological)
    scores_over_time = [
        ScorePoint(
            session_id=s.id,
            date=s.created_at.strftime("%Y-%m-%d"),
            average_score=round(s.average_score, 2),
            target_role=s.target_role,
        )
        for s in reversed(completed)
        if s.average_score is not None
    ]

    # Category performance from evaluations
    cat_scores: dict[str, list[float]] = defaultdict(list)
    for e in evaluations:
        if e.overall_score is not None:
            # Determine category from the session
            cat = next(
                (s.question_type for s in sessions if s.id == e.session_id), "technical"
            )
            cat_scores[cat].append(e.overall_score)

    category_performance = [
        CategoryPerformance(
            category=cat,
            avg_score=round(sum(scores) / len(scores), 2),
            count=len(scores),
        )
        for cat, scores in sorted(cat_scores.items())
    ]

    # Difficulty performance from sessions
    diff_scores: dict[str, list[float]] = defaultdict(list)
    for s in completed:
        if s.average_score is not None:
            diff_scores[s.difficulty].append(s.average_score)

    difficulty_performance = [
        DifficultyPerformance(
            difficulty=diff,
            avg_score=round(sum(scores) / len(scores), 2),
            count=len(scores),
        )
        for diff, scores in sorted(diff_scores.items())
    ]

    # Topic performance from evaluations
    topic_scores: dict[str, list[float]] = defaultdict(list)
    for e in evaluations:
        if e.topic and e.overall_score is not None:
            topic_scores[e.topic].append(e.overall_score)

    topic_performance = [
        TopicPerformance(
            topic=topic,
            avg_score=round(sum(scores) / len(scores), 2),
            count=len(scores),
        )
        for topic, scores in sorted(topic_scores.items())
    ]

    return PerformanceData(
        scores_over_time=scores_over_time,
        category_performance=category_performance,
        difficulty_performance=difficulty_performance,
        topic_performance=topic_performance,
    )


# ── Skill Gaps ────────────────────────────────────────────────────────────────

async def get_skill_gaps(db: AsyncSession, user_id: int) -> SkillGapData:
    # Fetch user profile
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()

    profile_skills: list[str] = []
    if user and user.skills:
        profile_skills = [s.strip() for s in user.skills.split("|") if s.strip()]
    if user and user.programming_languages:
        langs = [l.strip() for l in user.programming_languages.split("|") if l.strip()]
        profile_skills.extend(langs)

    target_role = user.target_role.value if user else None

    # Fetch evaluations
    sessions = await _get_all_sessions(db, user_id)
    session_ids = [s.id for s in sessions]
    evaluations = await _get_all_evaluations(db, session_ids)

    # Collect missing concepts from evaluations
    missing_counter: dict[str, int] = defaultdict(int)
    for e in evaluations:
        if e.missing_concepts:
            try:
                concepts = json.loads(e.missing_concepts)
                for c in concepts:
                    missing_counter[c] += 1
            except (json.JSONDecodeError, TypeError):
                pass

    # Sort missing concepts by frequency
    missing_sorted = sorted(missing_counter, key=lambda k: missing_counter[k], reverse=True)

    # Identify weak topics (avg score < 6.5)
    topic_scores: dict[str, list[float]] = defaultdict(list)
    for e in evaluations:
        if e.topic and e.overall_score is not None:
            topic_scores[e.topic].append(e.overall_score)

    weak_topics = [
        WeakTopic(
            topic=topic,
            avg_score=round(sum(scores) / len(scores), 2),
            frequency=len(scores),
        )
        for topic, scores in topic_scores.items()
        if (sum(scores) / len(scores)) < 6.5
    ]
    weak_topics.sort(key=lambda t: t.avg_score)

    # Identify weak skills (appeared in missing_concepts or weak_topics)
    weak_skill_set: set[str] = set()
    for c in missing_sorted[:10]:
        weak_skill_set.add(c)
    for wt in weak_topics:
        weak_skill_set.add(wt.topic)

    # Strong skills = profile skills NOT in weak set
    profile_skill_lower = {s.lower(): s for s in profile_skills}
    weak_lower = {w.lower() for w in weak_skill_set}

    strong_skills = [
        orig for lower, orig in profile_skill_lower.items()
        if lower not in weak_lower
    ]
    weak_skills = [
        orig for lower, orig in profile_skill_lower.items()
        if lower in weak_lower
    ]
    # Also include missing concepts not in profile as "gaps"
    additional_gaps = [
        c for c in missing_sorted[:10]
        if c.lower() not in profile_skill_lower
    ]

    return SkillGapData(
        strong_skills=strong_skills,
        weak_skills=weak_skills,
        missing_concepts=additional_gaps,
        weak_topics=weak_topics,
        profile_skills=profile_skills,
        target_role=target_role,
    )


# ── Interview History ─────────────────────────────────────────────────────────

async def get_interview_history(db: AsyncSession, user_id: int) -> InterviewHistory:
    sessions = await _get_all_sessions(db, user_id)

    items = [
        HistoryItem(
            session_id=s.id,
            target_role=s.target_role,
            experience_level=s.experience_level,
            question_type=s.question_type,
            difficulty=s.difficulty,
            total_questions=s.total_questions,
            answered_questions=s.answered_questions,
            average_score=round(s.average_score, 2) if s.average_score else None,
            status=s.status.value if hasattr(s.status, "value") else str(s.status),
            created_at=s.created_at.isoformat(),
        )
        for s in sessions
    ]

    return InterviewHistory(sessions=items, total_count=len(items))
