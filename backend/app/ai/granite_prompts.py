"""
Granite prompt templates for PrepPilot AI.

Design rules:
- Each template is a function returning a complete, self-contained prompt string.
- Prompts instruct Granite to return strict JSON — never markdown fences, never prose.
- Few-shot examples inside the prompt anchor the JSON schema.
- Prompts are versioned via the function name suffix (v1).
- Personal data (name, email) is NEVER included in prompts sent to IBM.
"""
from __future__ import annotations


# ── Question generation ───────────────────────────────────────────────────────

def build_question_generation_prompt(
    *,
    target_role: str,
    experience_level: str,
    question_type: str,
    skills: list[str],
    num_questions: int = 5,
    topic_hint: str | None = None,
) -> str:
    skills_str = ", ".join(skills[:8]) if skills else "general software development"
    topic_line = f"- Topic: {topic_hint}" if topic_hint else ""
    role_display = target_role.replace("_", " ").title()

    return f"""You are PrepPilot AI. Generate exactly {num_questions} interview questions as a JSON array.

Role: {role_display} | Level: {experience_level} | Type: {question_type} | Skills: {skills_str}
{topic_line}

OUTPUT RULES (strictly follow):
- Return ONLY a JSON array [ ... ] with no text before or after.
- Each element has these exact keys:
  "question"      – interview question (1–3 sentences)
  "category"      – one of: "technical","behavioural","hr","project"
  "difficulty"    – one of: "beginner","intermediate","advanced"
  "key_points"    – array of 2–3 short strings (key concepts)
  "sample_answer" – 1–2 sentence model answer
  "tips"          – one short preparation tip

Example (do not copy — generate original questions):
[
  {{"question":"What is the difference between a list and a tuple in Python?","category":"technical","difficulty":"beginner","key_points":["Mutability","Memory","Use cases"],"sample_answer":"Lists are mutable and tuples are immutable. Use tuples for fixed data and lists when you need to modify elements.","tips":"Know when to prefer one over the other."}}
]

Output {num_questions} questions for {experience_level}-level {role_display}:
["""


# ── Answer evaluation ─────────────────────────────────────────────────────────

def build_evaluation_prompt(
    *,
    question: str,
    candidate_answer: str,
    question_type: str,
    experience_level: str,
    target_role: str,
) -> str:
    # Truncate candidate answer to avoid huge prompts
    answer_excerpt = candidate_answer[:1200].strip()

    return f"""You are PrepPilot AI, an expert technical interviewer and coach.
Evaluate the following interview answer using a transparent rubric.

Question: {question}
Question category: {question_type}
Candidate experience level: {experience_level}
Target role: {target_role}

Candidate's answer:
\"\"\"
{answer_excerpt}
\"\"\"

Scoring rubric (each dimension scored 0–10):
- technical_correctness: Is the answer factually and technically accurate?
- relevance: Does it directly address what was asked?
- conceptual_understanding: Does the candidate demonstrate deep understanding, not just surface recall?
- completeness: Are all important aspects covered?
- communication_clarity: Is it clear, well-structured and easy to follow?

Rules:
1. Return ONLY a JSON object. No markdown, no explanation, no code fences.
2. The object must have exactly these keys: "scores", "overall_score", "strengths", "weaknesses", "missing_concepts", "improved_answer", "verdict".
3. "scores" is an object with the five rubric keys above, each a number 0-10.
4. "overall_score" is the average of the five scores, rounded to one decimal place.
5. "strengths" is a list of 1-3 short strings.
6. "weaknesses" is a list of 1-3 short strings (empty list if none).
7. "missing_concepts" is a list of concepts not covered (empty list if complete).
8. "improved_answer" is a concise, well-structured model answer (max 300 words).
9. "verdict" is one of: "excellent", "good", "needs_improvement", "incomplete".
10. Be constructive and specific. Do not make personal remarks about the candidate.
11. Scores reflect answer quality only — they do not predict hiring outcomes.

Return only the JSON object (start your response with {{ ):
{{"""


# ── RAG-grounded question generation ─────────────────────────────────────────

def build_rag_question_generation_prompt(
    *,
    target_role: str,
    experience_level: str,
    question_type: str,
    skills: list[str],
    num_questions: int = 5,
    topic_hint: str | None = None,
    retrieved_context: str,
) -> str:
    """
    RAG-augmented prompt: Granite uses the retrieved knowledge base context
    to generate grounded, accurate interview questions and answers.

    Token budget (ibm/granite-4-h-small, ~4096 context window):
      Context section: ≤1500 chars ≈ 375 tokens
      Prompt wrapper + profile: ≈ 300 tokens
      Example: ≈ 100 tokens
      Total prompt: ≈ 775 tokens
      Remaining for output (max_new_tokens=1800): up to 1800 tokens
      Per question budget at max_new_tokens=1800: ≈ 360 tokens
      This comfortably fits 5 compact questions.
    """
    skills_str = ", ".join(skills[:8]) if skills else "general software development"
    topic_line = f"- Topic: {topic_hint}" if topic_hint else ""
    role_display = target_role.replace("_", " ").title()

    # Hard limit: 1500 chars ≈ 375 tokens — leaves ample output budget
    context_body = retrieved_context[:1500] if retrieved_context else ""
    context_section = (
        f"Reference Knowledge (use as primary source):\n---\n{context_body}\n---\n"
        "Ground answers in the above context. For gaps, use established best practices.\n"
    ) if context_body else ""

    return f"""You are PrepPilot AI. Generate exactly {num_questions} interview questions as a JSON array.

{context_section}
Role: {role_display} | Level: {experience_level} | Type: {question_type} | Skills: {skills_str}
{topic_line}

OUTPUT RULES (strictly follow):
- Return ONLY a JSON array [ ... ] with no text before or after.
- Each element has these exact keys:
  "question"      – interview question (1–3 sentences)
  "category"      – one of: "technical","behavioural","hr","project"
  "difficulty"    – one of: "beginner","intermediate","advanced"
  "key_points"    – array of 2–3 short strings (key concepts from the reference)
  "sample_answer" – 1–2 sentence model answer (grounded in reference knowledge)
  "tips"          – one short preparation tip

Example (do not copy — generate original questions):
[
  {{"question":"What is the difference between a list and a tuple in Python?","category":"technical","difficulty":"beginner","key_points":["Mutability","Memory"],"sample_answer":"Lists are mutable; tuples are immutable. Use tuples for fixed data.","tips":"Know when to prefer one over the other."}}
]

Output {num_questions} questions for {experience_level}-level {role_display}:
["""
