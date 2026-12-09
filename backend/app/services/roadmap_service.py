"""
Roadmap service — generates and manages personalised learning roadmaps.

In AI_MOCK_MODE=true the roadmap is generated from static templates.
In production mode it uses IBM Granite via granite_client.py + RAG context.
All generated items are saved to the DB for persistence and progress tracking.
"""
from __future__ import annotations
import json
import logging
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.roadmap import RoadmapItem, RoadmapPriority, RoadmapStatus
from app.schemas.roadmap_schemas import (
    RoadmapItemOut,
    RoadmapResponse,
    UpdateProgressResponse,
)
from app.services.analytics_service import get_skill_gaps
from app.config import get_settings

logger = logging.getLogger(__name__)


# ── Mock roadmap templates ────────────────────────────────────────────────────

_MOCK_ROADMAP_TEMPLATES: list[dict] = [
    {
        "topic": "Data Structures & Algorithms",
        "description": (
            "Strengthen your understanding of core data structures (arrays, linked lists, "
            "trees, graphs) and common algorithms (sorting, searching, dynamic programming). "
            "These fundamentals appear in almost every technical interview."
        ),
        "priority": "high",
        "source": "mock_gap_analysis",
        "learning_objectives": [
            "Understand time and space complexity (Big-O notation)",
            "Implement binary search and sorting algorithms from scratch",
            "Solve at least 20 LeetCode problems covering arrays and trees",
            "Understand recursion and backtracking patterns",
        ],
        "practice_questions": [
            "What is the time complexity of QuickSort in the average and worst case?",
            "How do you detect a cycle in a linked list?",
            "Explain dynamic programming with a Fibonacci example.",
        ],
    },
    {
        "topic": "System Design Fundamentals",
        "description": (
            "Learn to design scalable, distributed systems. Covers load balancing, "
            "caching, database sharding, microservices, and CAP theorem."
        ),
        "priority": "high",
        "source": "mock_gap_analysis",
        "learning_objectives": [
            "Understand CAP theorem and its trade-offs",
            "Design a URL shortener from first principles",
            "Explain horizontal vs vertical scaling",
            "Understand when to use SQL vs NoSQL databases",
        ],
        "practice_questions": [
            "How would you design a notification service for millions of users?",
            "What is the difference between horizontal and vertical scaling?",
            "Explain consistent hashing and when it is useful.",
        ],
    },
    {
        "topic": "Object-Oriented Design",
        "description": (
            "Reinforce SOLID principles and common design patterns. Understand when to "
            "apply patterns like Factory, Singleton, Observer, and Strategy."
        ),
        "priority": "medium",
        "source": "mock_gap_analysis",
        "learning_objectives": [
            "Apply all five SOLID principles to real code",
            "Implement three design patterns from scratch (Factory, Observer, Strategy)",
            "Identify design pattern usage in open-source projects",
            "Explain composition vs inheritance with examples",
        ],
        "practice_questions": [
            "Explain the Open/Closed Principle with a code example.",
            "When would you choose composition over inheritance?",
            "What problem does the Observer pattern solve?",
        ],
    },
    {
        "topic": "Concurrency & Async Programming",
        "description": (
            "Deepen your understanding of threading, multiprocessing, and async/await "
            "patterns. Understand common pitfalls like race conditions and deadlocks."
        ),
        "priority": "medium",
        "source": "mock_gap_analysis",
        "learning_objectives": [
            "Explain the GIL and its impact on Python threading",
            "Write a simple async HTTP client using asyncio",
            "Understand the difference between threads, processes, and coroutines",
            "Identify and fix a race condition in sample code",
        ],
        "practice_questions": [
            "What is the difference between asyncio and threading in Python?",
            "How do you prevent race conditions when multiple threads write to a shared variable?",
            "Explain the event loop in asynchronous programming.",
        ],
    },
    {
        "topic": "Behavioural & Soft Skills",
        "description": (
            "Prepare structured answers to behavioural questions using the STAR framework. "
            "Practice storytelling for leadership, conflict, and failure scenarios."
        ),
        "priority": "low",
        "source": "mock_gap_analysis",
        "learning_objectives": [
            "Prepare 5 STAR stories covering different competencies",
            "Practice each story until delivery takes under 2 minutes",
            "Learn to pivot stories to multiple question types",
            "Develop a personal 'greatest achievement' narrative",
        ],
        "practice_questions": [
            "Tell me about a time you disagreed with your manager.",
            "Describe a situation where you had to learn something quickly under pressure.",
            "Give an example of a project where you demonstrated leadership.",
        ],
    },
]


def _build_mock_roadmap(user_id: int, skill_gaps: object) -> list[dict]:
    """
    Build a mock roadmap by prioritising items based on identified skill gaps.
    Weak topics bubble their related template to 'high' priority.
    """
    items = []
    weak_topic_names = {wt.topic.lower() for wt in (skill_gaps.weak_topics or [])}
    missing = {c.lower() for c in (skill_gaps.missing_concepts or [])}

    for idx, template in enumerate(_MOCK_ROADMAP_TEMPLATES):
        priority = template["priority"]
        # Boost priority if the topic matches a known gap
        topic_lower = template["topic"].lower()
        if any(wt in topic_lower or topic_lower in wt for wt in weak_topic_names | missing):
            priority = "high"

        items.append({
            **template,
            "user_id": user_id,
            "priority": priority,
            "status": "pending",
            "order_index": idx,
        })

    return items


def _item_to_out(item: RoadmapItem) -> RoadmapItemOut:
    return RoadmapItemOut(
        id=item.id,
        user_id=item.user_id,
        topic=item.topic,
        description=item.description,
        priority=item.priority.value if hasattr(item.priority, "value") else str(item.priority),
        status=item.status.value if hasattr(item.status, "value") else str(item.status),
        source=item.source,
        learning_objectives=json.loads(item.learning_objectives) if item.learning_objectives else [],
        practice_questions=json.loads(item.practice_questions) if item.practice_questions else [],
        order_index=item.order_index,
        created_at=item.created_at.isoformat(),
        updated_at=item.updated_at.isoformat(),
    )


# ── Public service functions ──────────────────────────────────────────────────

async def generate_roadmap(db: AsyncSession, user_id: int) -> RoadmapResponse:
    """
    Generate (or regenerate) a personalised roadmap for the user.

    - AI_MOCK_MODE=true  → static templates, clearly labelled as mock.
    - AI_MOCK_MODE=false → IBM Granite + RAG; raises GraniteError on failure
                           (never silently returns unlabelled mock output).

    Clears any existing roadmap items for this user before saving new ones.
    """
    mock_mode = get_settings().ai_mock_mode

    # Always run gap analysis to inform roadmap generation
    skill_gaps = await get_skill_gaps(db, user_id)

    # Delete existing roadmap items for this user
    await db.execute(delete(RoadmapItem).where(RoadmapItem.user_id == user_id))
    await db.flush()

    if mock_mode:
        item_dicts = _build_mock_roadmap(user_id, skill_gaps)
    else:
        # Live mode: call IBM Granite — do NOT catch the error here.
        # If Granite fails the exception propagates to the API route which
        # returns HTTP 500 with an informative message.  This prevents the
        # UI from silently receiving unlabelled mock content when live mode
        # is configured.
        logger.info("Generating roadmap with IBM Granite (AI_MOCK_MODE=false)")
        item_dicts = await _generate_with_granite(user_id, skill_gaps)

    # Save all items to DB
    db_items: list[RoadmapItem] = []
    for d in item_dicts:
        obj = RoadmapItem(
            user_id=user_id,
            topic=d["topic"],
            description=d.get("description"),
            priority=RoadmapPriority(d.get("priority", "medium")),
            status=RoadmapStatus.PENDING,
            source=d.get("source"),
            learning_objectives=json.dumps(d.get("learning_objectives", [])),
            practice_questions=json.dumps(d.get("practice_questions", [])),
            order_index=d.get("order_index", 0),
        )
        db.add(obj)
        db_items.append(obj)

    await db.flush()
    for obj in db_items:
        await db.refresh(obj)

    disclaimer = (
        "⚠ This roadmap was generated using mock templates (AI_MOCK_MODE=true). "
        "It is not personalised by IBM Granite. Enable IBM watsonx.ai credentials "
        "to receive a genuinely AI-generated learning roadmap."
    ) if mock_mode else None

    return RoadmapResponse(
        items=[_item_to_out(item) for item in db_items],
        total_count=len(db_items),
        completed_count=0,
        mock_mode=mock_mode,
        mock_disclaimer=disclaimer,
    )


_ROADMAP_WRAPPER_KEYS = ("items", "roadmap", "roadmap_items", "results", "data", "output")


async def _generate_with_granite(user_id: int, skill_gaps: object) -> list[dict]:
    """
    Call IBM Granite to produce a personalised roadmap from skill gap data.
    Returns a list of item dicts in the same format as _build_mock_roadmap.

    Raises GraniteError (or a subclass) if the IBM call fails — the caller
    (generate_roadmap) is responsible for deciding how to handle the failure.
    Does NOT silently fall back to mock templates; that decision belongs to the
    caller so it can label the response correctly.
    """
    from app.core.granite_client import get_granite_client, GraniteError, ROADMAP_PARAMS
    from app.utils.json_repair import parse_json_safe

    client = get_granite_client()
    prompt = _build_roadmap_prompt(skill_gaps)

    # Use ROADMAP_PARAMS (max_new_tokens=1200) via generate_async
    raw = await client.generate_async(prompt, params=ROADMAP_PARAMS)

    parsed = parse_json_safe(raw)

    # Accept multiple Granite response shapes
    if isinstance(parsed, list):
        items = parsed
    elif isinstance(parsed, dict):
        # Check known wrapper keys
        items = None
        for key in _ROADMAP_WRAPPER_KEYS:
            val = parsed.get(key)
            if isinstance(val, list) and val:
                items = val
                break
        if items is None:
            # Single item dict
            if "topic" in parsed:
                items = [parsed]
            else:
                logger.warning(
                    "Granite roadmap response was a dict without a known wrapper key. "
                    "type=%s keys=%s raw[:200]=%s",
                    type(parsed).__name__, list(parsed.keys()), raw[:200],
                )
                raise GraniteError(
                    "Granite returned a valid JSON response but in an unexpected format. "
                    "Expected a JSON array of roadmap items."
                )
    else:
        logger.warning(
            "Granite roadmap response was not a list or dict. "
            "type=%s raw[:200]=%s", type(parsed).__name__, raw[:200]
        )
        raise GraniteError(
            "Granite returned a valid JSON response but in an unexpected format. "
            "Expected a JSON array of roadmap items."
        )

    # Normalise and add user_id / order_index
    _TOPIC_ALIASES = ("topic", "title", "name", "subject", "area", "skill")
    result = []
    for idx, item in enumerate(items):
        # Accept plain strings as topic-only items (Granite sometimes returns these)
        if isinstance(item, str) and item.strip():
            result.append({
                "user_id": user_id,
                "topic": item.strip(),
                "description": "",
                "priority": "medium",
                "status": "pending",
                "source": "granite_gap_analysis",
                "learning_objectives": [],
                "practice_questions": [],
                "order_index": idx,
            })
            continue
        if not isinstance(item, dict):
            continue
        # Find topic using alias list
        topic = ""
        for _k in _TOPIC_ALIASES:
            _v = item.get(_k)
            if _v and str(_v).strip():
                topic = str(_v).strip()
                break
        if not topic:
            logger.debug("Skipping roadmap item with no topic: keys=%s", list(item.keys()))
            continue
        result.append({
            "user_id": user_id,
            "topic": topic,
            "description": str(item.get("description", item.get("desc", item.get("summary", "")))),
            "priority": item.get("priority", "medium"),
            "status": "pending",
            "source": "granite_gap_analysis",
            "learning_objectives": item.get("learning_objectives", item.get("objectives", [])),
            "practice_questions": item.get("practice_questions", item.get("questions", [])),
            "order_index": idx,
        })

    if not result:
        logger.error(
            "No roadmap items extracted from %d raw items. First raw item: %r",
            len(items), items[0] if items else None,
        )
        raise GraniteError(
            "Granite returned a JSON array but it contained no usable roadmap items."
        )

    return result


def _build_roadmap_prompt(skill_gaps: object) -> str:
    weak = ", ".join(skill_gaps.weak_skills[:6]) if skill_gaps.weak_skills else "none identified"
    missing = ", ".join(skill_gaps.missing_concepts[:5]) if skill_gaps.missing_concepts else "none"
    topics = (
        ", ".join(f"{wt.topic} ({wt.avg_score:.1f}/10)" for wt in skill_gaps.weak_topics[:4])
        if skill_gaps.weak_topics else "none"
    )
    role = skill_gaps.target_role or "software developer"

    return f"""You are a career coach. Generate 5 learning roadmap items as a JSON array.

Candidate: {role} | Weak skills: {weak} | Missing: {missing} | Low topics: {topics}

OUTPUT RULES:
- Return ONLY a JSON array [ ... ] starting immediately with [
- Each element has: "topic" (str), "description" (1-2 sentences), "priority" ("high"|"medium"|"low"), "learning_objectives" (2-3 strings), "practice_questions" (2 strings)

Example:
[{{"topic":"Data Structures","description":"Arrays, linked lists, trees.","priority":"high","learning_objectives":["Implement stack from scratch","Solve BFS/DFS problems"],"practice_questions":["What is a hash table?","Explain binary search."]}}]

Output 5 roadmap items for a {role}:
["""


async def get_roadmap(db: AsyncSession, user_id: int) -> RoadmapResponse:
    """Retrieve existing roadmap items for a user."""
    result = await db.execute(
        select(RoadmapItem)
        .where(RoadmapItem.user_id == user_id)
        .order_by(RoadmapItem.order_index)
    )
    items = list(result.scalars().all())
    completed_count = sum(
        1 for item in items
        if (item.status.value if hasattr(item.status, "value") else str(item.status)) == "completed"
    )
    return RoadmapResponse(
        items=[_item_to_out(item) for item in items],
        total_count=len(items),
        completed_count=completed_count,
        mock_mode=get_settings().ai_mock_mode,
        mock_disclaimer=None,
    )


async def update_roadmap_item(
    db: AsyncSession, item_id: int, status: str
) -> UpdateProgressResponse | None:
    """Update the status of a roadmap item. Returns None if not found."""
    result = await db.execute(
        select(RoadmapItem).where(RoadmapItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    if item is None:
        return None

    item.status = RoadmapStatus(status)
    await db.flush()
    await db.refresh(item)

    return UpdateProgressResponse(
        id=item.id,
        status=item.status.value,
        updated_at=item.updated_at.isoformat(),
    )
