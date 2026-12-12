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
    """Build a calibrated, evidence-based interview evaluation prompt."""

    answer_excerpt = candidate_answer[:1200].strip()

    return f"""You are PrepPilot AI, an experienced technical interviewer
and interview coach.

Your task is to evaluate the candidate's actual submitted answer objectively.
You must judge the answer using the question, role, and experience level.
Do not assume the answer is correct. Do not give generic or default scores.

INTERVIEW CONTEXT
Question: {question}
Question category: {question_type}
Candidate experience level: {experience_level}
Target role: {target_role}

CANDIDATE ANSWER:
\"\"\"
{answer_excerpt}
\"\"\"

SCORING RUBRIC

Give each of the five evaluation dimensions an independent score
from 0 to 10.

Use the following scoring anchors:

0-2: Very poor
- Incorrect, irrelevant, or almost entirely missing.
- Demonstrates little or no understanding.

3-4: Below expectations
- Shows limited understanding.
- Contains major omissions, errors, or unclear explanations.

5-6: Partially satisfactory
- Contains some correct and relevant information.
- Demonstrates basic understanding but misses important details.

7-8: Good
- Mostly accurate, relevant, and clearly explained.
- Has only minor omissions or weaknesses.

9-10: Excellent
- Accurate, comprehensive, and clearly explained.
- Demonstrates strong understanding with appropriate details
  and examples where relevant.

IMPORTANT SCORE CALIBRATION

1. Use the entire 0-10 scale appropriately.
2. A score of 5 is not a default, neutral, or fallback score.
3. Never assign 5 to every dimension automatically.
4. Do not copy the same score across dimensions without
   independent evidence supporting each score.
5. A technically correct but very short answer may receive
   a reasonable technical correctness score but a lower
   completeness score.
6. An answer that repeats keywords without explaining them
   must not receive a high conceptual understanding score.
7. An answer that is irrelevant must receive a low relevance score,
   even if it contains technically correct statements.
8. Do not award points for concepts that are not present
   in the candidate's answer.
9. Evaluate the answer against the stated experience level.
10. Do not expect advanced-level details from a beginner unless
    those details are necessary to answer the question correctly.
11. Do not inflate scores to make feedback appear encouraging.
12. Do not reduce scores merely because the answer is concise
    if it fully answers the question.

EVALUATION DIMENSIONS

1. technical_correctness:
   Evaluate factual and technical accuracy.
   Identify incorrect definitions, misleading claims,
   and technical mistakes.

2. relevance:
   Evaluate whether the candidate directly answers the question.
   Penalize unrelated content and failure to address the question.

3. conceptual_understanding:
   Evaluate whether the candidate demonstrates genuine
   understanding of the underlying concept.
   Distinguish explanation and reasoning from simple keyword
   repetition or memorized definitions.

4. completeness:
   Evaluate whether the answer covers the important points
   needed to answer the question at the candidate's level.
   Identify significant missing concepts and explanations.

5. communication_clarity:
   Evaluate organization, readability, logical flow,
   and whether the explanation is understandable.
   Do not confuse a short answer with an unclear answer.

FEEDBACK REQUIREMENTS

- Strengths must identify specific things the candidate
  actually explained correctly.
- Weaknesses must identify specific errors or shortcomings.
- Missing concepts must list important ideas absent
  from the submitted answer.
- Do not repeat generic feedback across different evaluations.
- Do not invent strengths, weaknesses, or missing concepts.
- The improved answer must directly answer the original question.
- Keep the improved answer suitable for the candidate's
  stated experience level.
- Ensure the written feedback is consistent with the scores.

OVERALL SCORE CALCULATION

Calculate overall_score as:

(
  technical_correctness
  + relevance
  + conceptual_understanding
  + completeness
  + communication_clarity
) / 5

Round the result to exactly one decimal place.

Do not guess the overall score.
Do not calculate it using only some of the dimensions.

VERDICT RULES

Choose the verdict using the overall score:

- 9.0 to 10.0: "excellent"
- 7.0 to 8.9: "good"
- 4.0 to 6.9: "needs_improvement"
- 0.0 to 3.9: "incomplete"

OUTPUT REQUIREMENTS

Return ONLY one valid JSON object.
Do not use Markdown code fences.
Do not include introductory text or explanations outside the JSON.

The object must contain exactly these keys:

{{
  "scores": {{
    "technical_correctness": 0,
    "relevance": 0,
    "conceptual_understanding": 0,
    "completeness": 0,
    "communication_clarity": 0
  }},
  "overall_score": 0.0,
  "strengths": ["Specific evidence-based strength"],
  "weaknesses": ["Specific evidence-based weakness"],
  "missing_concepts": ["Important concept not covered"],
  "improved_answer": "A concise and technically correct model answer.",
  "verdict": "needs_improvement"
}}

All five scores must be numeric values between 0 and 10.
Do not return null.
Do not omit any required key.
Strengths and weaknesses must each contain 1-3 specific items.
Missing concepts must be an array, even when empty.
The improved answer must not exceed 300 words.

The scores reflect answer quality only. They do not predict
hiring outcomes or guarantee interview success.

Evaluate the candidate's answer now and return the JSON object:
{{"""


# ── RAG-grounded question generation ──────────────────────────────────────────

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
