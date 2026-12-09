"""
Mock AI service — returns clearly labelled static responses.

⚠️  THIS IS NOT IBM GRANITE OUTPUT.
    Mock responses are deterministic, pre-written examples used for development
    when IBM credentials are not configured (AI_MOCK_MODE=true).
    Every response includes a "mock_mode": true flag so calling code and the UI
    can display an unmistakable warning.
"""
from __future__ import annotations
import json


_MOCK_QUESTIONS_BY_ROLE: dict[str, list[dict]] = {
    "python_developer": [
        {
            "question": "What is the difference between a list and a tuple in Python?",
            "category": "technical",
            "difficulty": "beginner",
            "key_points": [
                "Lists are mutable; tuples are immutable",
                "Tuples are slightly faster for iteration",
                "Tuples can be used as dictionary keys",
                "Lists have more built-in methods",
            ],
            "sample_answer": (
                "A list is mutable, meaning its elements can be changed after creation, "
                "while a tuple is immutable. Tuples are generally used for heterogeneous data "
                "that should not change, such as coordinates. Lists are used for homogeneous "
                "collections that may grow or shrink. Tuples can serve as dictionary keys "
                "because they are hashable; lists cannot."
            ),
            "tips": "Know at least two practical use cases for each. Practice explaining immutability clearly.",
        },
        {
            "question": "Explain Python's GIL (Global Interpreter Lock) and its impact on multi-threading.",
            "category": "technical",
            "difficulty": "intermediate",
            "key_points": [
                "GIL allows only one thread to execute Python bytecode at a time",
                "Impact on CPU-bound vs I/O-bound tasks differs",
                "multiprocessing bypasses the GIL",
                "asyncio is cooperative concurrency, not true parallelism",
            ],
            "sample_answer": (
                "The GIL is a mutex that protects access to Python objects, preventing multiple "
                "threads from executing Python bytecode simultaneously. For I/O-bound tasks, "
                "threading still provides speedup because threads release the GIL during I/O waits. "
                "For CPU-bound tasks, the GIL limits performance — use multiprocessing instead. "
                "The GIL exists for memory safety in CPython's reference counting."
            ),
            "tips": "Be ready to give concrete code examples showing when to use threading vs multiprocessing vs asyncio.",
        },
        {
            "question": "What are Python decorators and how do they work?",
            "category": "technical",
            "difficulty": "intermediate",
            "key_points": [
                "A decorator is a higher-order function",
                "It wraps another function to modify or extend its behaviour",
                "Uses @syntax as syntactic sugar",
                "functools.wraps preserves the wrapped function's metadata",
            ],
            "sample_answer": (
                "A decorator is a function that takes another function as an argument and returns a "
                "modified version of it. The @decorator syntax is shorthand for func = decorator(func). "
                "Decorators are widely used for logging, authentication, caching (functools.lru_cache), "
                "and timing. Using functools.wraps ensures the wrapped function retains its __name__ and __doc__."
            ),
            "tips": "Write a simple timer decorator from scratch as practice. Know the difference between function and class decorators.",
        },
        {
            "question": "Tell me about a project where you solved a challenging technical problem.",
            "category": "project",
            "difficulty": "intermediate",
            "key_points": [
                "Use STAR format: Situation, Task, Action, Result",
                "Quantify the outcome if possible",
                "Highlight your specific contribution",
                "Mention technical decisions and trade-offs",
            ],
            "sample_answer": (
                "In a previous project, I built a data pipeline that was processing CSV files too slowly. "
                "I profiled the code and identified that string concatenation in a loop was the bottleneck. "
                "I replaced it with list comprehensions and vectorised Pandas operations, reducing processing "
                "time by 70%. I also added unit tests to prevent regressions."
            ),
            "tips": "Prepare 2-3 real project stories in STAR format. Practice delivering them in under 2 minutes.",
        },
        {
            "question": "Why are you interested in this role, and where do you see yourself in three years?",
            "category": "hr",
            "difficulty": "beginner",
            "key_points": [
                "Connect your skills to the role requirements",
                "Show genuine interest in the company's domain",
                "Demonstrate ambition balanced with realism",
                "Align your goals with the team's growth",
            ],
            "sample_answer": (
                "I am drawn to this role because it combines Python backend development with real-world "
                "data challenges, which aligns with my strengths. In three years, I hope to have deepened "
                "my expertise in distributed systems and taken ownership of a significant technical area, "
                "contributing both technically and by mentoring junior team members."
            ),
            "tips": "Research the company before the interview. Tailor your answer to their specific product or mission.",
        },
    ],
    "default": [
        {
            "question": "Explain the SOLID principles of object-oriented design.",
            "category": "technical",
            "difficulty": "intermediate",
            "key_points": [
                "Single Responsibility Principle",
                "Open/Closed Principle",
                "Liskov Substitution Principle",
                "Interface Segregation Principle",
                "Dependency Inversion Principle",
            ],
            "sample_answer": (
                "SOLID is an acronym for five OOP design principles. Single Responsibility: a class should "
                "have one reason to change. Open/Closed: open for extension, closed for modification. "
                "Liskov Substitution: subtypes must be substitutable for their base types. Interface "
                "Segregation: prefer many specific interfaces over one general one. Dependency Inversion: "
                "depend on abstractions, not concrete implementations."
            ),
            "tips": "Give a code example for at least two principles. Connect them to design patterns you know.",
        },
        {
            "question": "What is the difference between REST and GraphQL?",
            "category": "technical",
            "difficulty": "intermediate",
            "key_points": [
                "REST uses fixed endpoints; GraphQL uses a single endpoint",
                "GraphQL eliminates over-fetching and under-fetching",
                "REST is simpler to cache",
                "GraphQL has a strongly typed schema",
            ],
            "sample_answer": (
                "REST exposes multiple endpoints, each returning a fixed data shape. GraphQL exposes one "
                "endpoint and lets the client specify exactly what data it needs, eliminating over-fetching. "
                "REST is easier to cache with HTTP semantics. GraphQL is better for complex, graph-like data "
                "and when multiple clients have different data needs."
            ),
            "tips": "Know when to choose each. Mention trade-offs around caching and tooling.",
        },
        {
            "question": "Describe a time you disagreed with a team decision and how you handled it.",
            "category": "behavioural",
            "difficulty": "intermediate",
            "key_points": [
                "Show respect for others' perspectives",
                "Demonstrate data-driven or principled reasoning",
                "Explain how you reached a conclusion together",
                "Reflect on what you learned",
            ],
            "sample_answer": (
                "During a sprint planning session, I disagreed with choosing a NoSQL database for a heavily "
                "relational dataset. I prepared a comparison document with concrete performance projections "
                "and presented it to the team. We discussed the trade-offs openly and ultimately chose a "
                "relational DB with a caching layer. The key was to focus on technical merits, not personal preference."
            ),
            "tips": "Use STAR format. Show that you can advocate for your view while remaining collaborative.",
        },
        {
            "question": "What is your greatest technical strength and how have you applied it?",
            "category": "hr",
            "difficulty": "beginner",
            "key_points": [
                "Choose a genuine strength relevant to the role",
                "Back it up with a specific example",
                "Quantify the impact if possible",
                "Connect it to value you will bring",
            ],
            "sample_answer": (
                "My greatest strength is breaking down complex problems into manageable components. "
                "When I joined my previous team, I helped decompose a monolithic service into smaller modules, "
                "which reduced deployment time by 40% and made the codebase significantly easier to test."
            ),
            "tips": "Pick a strength that is backed by evidence. Avoid generic answers like 'I am a hard worker'.",
        },
        {
            "question": "Tell me about a project you are most proud of.",
            "category": "project",
            "difficulty": "beginner",
            "key_points": [
                "Explain the problem you solved",
                "Describe your technical decisions",
                "Highlight the outcome and impact",
                "Acknowledge challenges and how you overcame them",
            ],
            "sample_answer": (
                "I built an automated resume parser that extracted structured data from PDFs. The challenge "
                "was handling diverse formats. I used PyMuPDF for extraction and a combination of regex and "
                "NLP for parsing. The tool reduced manual data entry for the team by 80% and was eventually "
                "adopted across the department."
            ),
            "tips": "Prepare this story thoroughly — it is asked in almost every interview. Keep it under 2 minutes.",
        },
    ],
}

_MOCK_EVALUATION = {
    "scores": {
        "technical_correctness": 7.0,
        "relevance": 8.0,
        "conceptual_understanding": 7.0,
        "completeness": 6.5,
        "communication_clarity": 8.0,
    },
    "overall_score": 7.3,
    "strengths": [
        "Demonstrates a solid understanding of core concepts",
        "Answer is clearly structured and easy to follow",
    ],
    "weaknesses": [
        "Missing some advanced edge cases",
        "Could benefit from a concrete code example",
    ],
    "missing_concepts": [
        "Time complexity analysis",
        "Comparison with alternative approaches",
    ],
    "improved_answer": (
        "A strong answer would start by defining the concept precisely, then explain the underlying "
        "mechanism with a concrete example, discuss time and space complexity, mention common pitfalls, "
        "and conclude by comparing it with one alternative approach. For instance, when explaining "
        "binary search, one would note O(log n) complexity, the requirement for a sorted array, and "
        "compare it with linear search for small datasets."
    ),
    "verdict": "good",
}


def get_mock_questions(role: str, num: int = 5) -> list[dict]:
    """Return clearly labelled mock questions for the given role."""
    pool = _MOCK_QUESTIONS_BY_ROLE.get(role, _MOCK_QUESTIONS_BY_ROLE["default"])
    questions = (pool * ((num // len(pool)) + 1))[:num]
    for q in questions:
        q["_mock"] = True  # internal flag — stripped before API response
    return questions


def get_mock_evaluation() -> dict:
    """Return a clearly labelled mock evaluation result."""
    result = dict(_MOCK_EVALUATION)
    result["_mock"] = True
    return result
