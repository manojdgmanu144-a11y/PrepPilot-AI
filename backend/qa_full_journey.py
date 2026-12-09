"""
Full end-to-end QA journey for PrepPilot AI.
Run from the backend/ directory with venv activated.
"""
import sys, json, os
import requests

BASE = "http://127.0.0.1:8000/api/v1"
TIMEOUT = 30
AI_TIMEOUT = 150   # Granite calls can take up to 90 s

PASS = "[PASS]"
FAIL = "[FAIL]"
SKIP = "[SKIP]"

results = []

def check(label, ok, detail=""):
    status = PASS if ok else FAIL
    results.append((label, status, detail))
    print(f"{status}  {label}" + (f" - {detail}" if detail else ""))

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print("="*60)

# ----------------------------------------------------------
# 1. HEALTH
# ----------------------------------------------------------
section("1. Health check")
try:
    r = requests.get(f"{BASE}/health", timeout=TIMEOUT)
    data = r.json()
    check("Health endpoint returns 200", r.status_code == 200)
    check("Service name present", "service" in data)
except Exception as e:
    check("Health endpoint reachable", False, str(e))

try:
    r = requests.get(f"{BASE}/health/config", timeout=TIMEOUT)
    data = r.json()
    check("Health/config returns 200", r.status_code == 200)
    check("watsonx_configured=true", data.get("watsonx_configured") is True, str(data.get("watsonx_configured")))
    check("ai_mock_mode=false", data.get("ai_mock_mode") is False, str(data.get("ai_mock_mode")))
    check("granite_model_id present", bool(data.get("granite_model_id")), str(data.get("granite_model_id")))
except Exception as e:
    check("Health/config", False, str(e))

# ----------------------------------------------------------
# 2. PROFILE CRUD
# ----------------------------------------------------------
section("2. Profile creation & updates")
profile_id = None
import time as _time
_email = f"qa_journey_{int(_time.time())}@example.com"
try:
    # Correct schema: name (not full_name), target_role must be enum value
    payload = {
        "name": "QA Journey Tester",
        "email": _email,
        "target_role": "python_developer",
        "experience_level": "intermediate",
        "skills": ["Python", "FastAPI", "SQLAlchemy"],
    }
    r = requests.post(f"{BASE}/profiles", json=payload, timeout=TIMEOUT)
    check("Profile creation returns 2xx", r.status_code in (200, 201), str(r.status_code))
    if r.status_code in (200, 201):
        profile = r.json()
        profile_id = profile.get("id")
        check("Profile has ID", bool(profile_id), str(profile_id))
        check("Name matches", profile.get("name") == "QA Journey Tester")
        check("Skills stored", isinstance(profile.get("skills"), list) and len(profile["skills"]) > 0)
    else:
        print(f"  Response: {r.text[:300]}")
except Exception as e:
    check("Profile creation", False, str(e))

if profile_id:
    try:
        r = requests.get(f"{BASE}/profiles/{profile_id}", timeout=TIMEOUT)
        check("GET profile returns 200", r.status_code == 200)
        data = r.json()
        check("GET returns correct profile", data.get("id") == profile_id)
    except Exception as e:
        check("GET profile", False, str(e))

    try:
        r = requests.patch(f"{BASE}/profiles/{profile_id}", json={"skills": ["Python", "FastAPI", "Docker"]}, timeout=TIMEOUT)
        check("PATCH profile returns 200", r.status_code == 200, str(r.status_code))
        data = r.json()
        check("Updated skills persisted", "Docker" in data.get("skills", []))
    except Exception as e:
        check("PATCH profile", False, str(e))

# ----------------------------------------------------------
# 3. RESUME UPLOAD & PARSING
# ----------------------------------------------------------
section("3. Resume upload & parsing")

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "tests", "fixtures")
RESUME_PATH = os.path.join(FIXTURE_DIR, "sample_resume.pdf")
if not os.path.exists(RESUME_PATH):
    minimal_pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>"
        b"/Contents 4 0 R>>endobj\n"
        b"4 0 obj<</Length 44>>\nstream\n"
        b"BT /F1 12 Tf 100 700 Td (QA Tester Resume) Tj ET\n"
        b"endstream\nendobj\n"
        b"xref\n0 5\n0000000000 65535 f\n0000000009 00000 n\n"
        b"0000000058 00000 n\n0000000115 00000 n\n0000000274 00000 n\n"
        b"trailer<</Size 5/Root 1 0 R>>\nstartxref\n370\n%%EOF"
    )
    os.makedirs(FIXTURE_DIR, exist_ok=True)
    with open(RESUME_PATH, "wb") as f:
        f.write(minimal_pdf)
    print(f"  Created minimal PDF fixture")

if profile_id:
    try:
        with open(RESUME_PATH, "rb") as f:
            files = {"file": ("sample_resume.pdf", f, "application/pdf")}
            r = requests.post(
                f"{BASE}/resume/upload/{profile_id}",
                files=files,
                timeout=TIMEOUT
            )
        check("Resume upload returns 2xx", r.status_code in (200, 201), str(r.status_code))
        if r.status_code in (200, 201):
            extracted = r.json().get("extracted", {})
            # Upload returns extracted data; has_resume is only set after /resume/apply
            check("Upload returns extracted data", "raw_text_length" in extracted, str(list(extracted.keys())))
            # Now apply the resume data to profile (which sets has_resume=True)
            apply_payload = {
                "profile_id": profile_id,
                "extracted": extracted,
                "overwrite_skills": False,
                "overwrite_projects": False
            }
            r2 = requests.post(f"{BASE}/resume/apply", json=apply_payload, timeout=TIMEOUT)
            check("Resume apply returns 200", r2.status_code == 200, str(r2.status_code))
        else:
            print(f"  Upload error: {r.text[:300]}")
    except Exception as e:
        check("Resume upload", False, str(e))

    try:
        r = requests.get(f"{BASE}/profiles/{profile_id}", timeout=TIMEOUT)
        data = r.json()
        check("has_resume=true after apply", data.get("has_resume") is True, str(data.get("has_resume")))
    except Exception as e:
        check("has_resume check", False, str(e))
else:
    results.append(("Resume upload", SKIP, "No profile_id"))
    results.append(("has_resume flag", SKIP, "No profile_id"))
    print(f"{SKIP}  Resume upload - no profile created")

# ----------------------------------------------------------
# 4. AI - QUESTION GENERATION (non-RAG)
# ----------------------------------------------------------
section("4. AI question generation (direct, no RAG)")
try:
    payload = {
        "target_role": "Python Developer",
        "experience_level": "beginner",
        "question_type": "technical",
        "num_questions": 2,
        "skills": ["Python", "OOP"]
    }
    r = requests.post(f"{BASE}/ai/generate-questions", json=payload, timeout=AI_TIMEOUT)
    check("Generate questions returns 200", r.status_code == 200, str(r.status_code))
    if r.status_code == 200:
        data = r.json()
        qs = data.get("questions", [])
        check("Returns questions list", isinstance(qs, list) and len(qs) > 0, f"{len(qs)} questions")
        if qs:
            q = qs[0]
            check("Question has 'question' field", "question" in q)
            check("Question has 'category' field", "category" in q)
            check("Question has 'difficulty' field", "difficulty" in q)
            check("mock_mode=false", data.get("mock_mode") is False, str(data.get("mock_mode")))
    else:
        print(f"  Response: {r.text[:400]}")
except Exception as e:
    check("AI question generation", False, str(e))

# ----------------------------------------------------------
# 5. RAG - GENERATE QUESTIONS
# ----------------------------------------------------------
section("5. RAG question generation")
try:
    payload = {
        "target_role": "Python Developer",
        "experience_level": "beginner",
        "question_type": "technical",
        "skills": ["Python", "OOP", "Data Structures"],
        "num_questions": 2,
        "topic_hint": "Python fundamentals and object-oriented programming",
        "use_rag": True
    }
    r = requests.post(f"{BASE}/rag/generate", json=payload, timeout=AI_TIMEOUT)
    check("RAG generate returns 200", r.status_code == 200, str(r.status_code))
    if r.status_code == 200:
        data = r.json()
        qs = data.get("questions", [])
        check("RAG returns questions", isinstance(qs, list) and len(qs) > 0, f"{len(qs)} questions")
        check("retrieval_grounded=true", data.get("retrieval_grounded") is True)
        check("sources present", isinstance(data.get("sources"), list) and len(data.get("sources", [])) > 0)
        check("mock_mode=false", data.get("mock_mode") is False, str(data.get("mock_mode")))
        if qs:
            q = qs[0]
            check("RAG question schema: question field", "question" in q)
            check("RAG question schema: difficulty field", "difficulty" in q)
    else:
        print(f"  Response: {r.text[:500]}")
except Exception as e:
    check("RAG question generation", False, str(e))

# ----------------------------------------------------------
# 6. KNOWLEDGE BASE
# ----------------------------------------------------------
section("6. Knowledge base")
try:
    r = requests.get(f"{BASE}/knowledge/stats", timeout=TIMEOUT)
    check("Knowledge stats returns 200", r.status_code == 200, str(r.status_code))
    if r.status_code == 200:
        data = r.json()
        total = data.get("total_chunks", 0)
        check("Knowledge base has chunks", total > 0, f"{total} chunks")
except Exception as e:
    check("Knowledge stats", False, str(e))

try:
    payload = {"query": "Python OOP concepts", "n_results": 3}
    r = requests.post(f"{BASE}/knowledge/search", json=payload, timeout=TIMEOUT)
    check("Knowledge search returns 200", r.status_code == 200, str(r.status_code))
    if r.status_code == 200:
        data = r.json()
        res_list = data.get("results", [])
        check("Search returns results", len(res_list) > 0, f"{len(res_list)} results")
        if res_list:
            check("Results have source field", "source" in res_list[0] or "metadata" in res_list[0])
except Exception as e:
    check("Knowledge search", False, str(e))

# ----------------------------------------------------------
# 7. MOCK INTERVIEW SESSION
# ----------------------------------------------------------
section("7. Mock interview session")
session_id = None
question_id = None
if profile_id:
    try:
        payload = {
            "profile_id": profile_id,
            "target_role": "Python Developer",
            "experience_level": "intermediate",
            "question_type": "technical",
            "difficulty": "intermediate",
            "num_questions": 2
        }
        r = requests.post(f"{BASE}/interviews/start", json=payload, timeout=AI_TIMEOUT)
        check("Interview start returns 2xx", r.status_code in (200, 201), str(r.status_code))
        if r.status_code in (200, 201):
            data = r.json()
            session_id = data.get("session_id")
            check("Session ID returned", bool(session_id))
            first_q = data.get("current_question") or data.get("first_question") or data.get("question")
            if isinstance(first_q, dict):
                question_id = first_q.get("id")
            check("First question returned", bool(first_q))
            check("mock_mode=false", data.get("mock_mode") is False, str(data.get("mock_mode")))
        else:
            print(f"  Response: {r.text[:400]}")
    except Exception as e:
        check("Interview start", False, str(e))

    if session_id and question_id:
        try:
            # Correct endpoint: /interviews/{session_id}/answer, body: {"answer": "..."}
            payload = {
                "answer": "Python uses classes for OOP. Encapsulation hides data with private attributes. Inheritance lets a child class reuse parent methods. Polymorphism allows different types to respond to the same interface."
            }
            r = requests.post(f"{BASE}/interviews/{session_id}/answer", json=payload, timeout=AI_TIMEOUT)
            check("Submit answer returns 200", r.status_code == 200, str(r.status_code))
            if r.status_code == 200:
                data = r.json()
                eval_data = data.get("evaluation", {})
                score = eval_data.get("overall_score") or data.get("score")
                check("Evaluation present", bool(eval_data))
                check("Score present", score is not None, f"score={score}")
                # mock_mode lives inside evaluation, not at top level of SubmitAnswerResponse
                check("mock_mode=false (eval)", eval_data.get("mock_mode") is False, str(eval_data.get("mock_mode")))
                check("is_complete field present", "is_complete" in data)
            else:
                print(f"  Response: {r.text[:400]}")
        except Exception as e:
            check("Submit answer", False, str(e))

        try:
            r = requests.post(f"{BASE}/interviews/{session_id}/complete", timeout=AI_TIMEOUT)
            check("Complete session returns 200", r.status_code == 200, str(r.status_code))
            if r.status_code == 200:
                data = r.json()
                check("Session status=completed", data.get("status") == "completed")
        except Exception as e:
            check("Complete session", False, str(e))

        try:
            r = requests.get(f"{BASE}/interviews/{session_id}", timeout=TIMEOUT)
            check("GET session returns 200", r.status_code == 200, str(r.status_code))
            if r.status_code == 200:
                data = r.json()
                check("Session has questions list", "questions" in data or "session_id" in data)
        except Exception as e:
            check("GET session details", False, str(e))
    elif session_id:
        results.append(("Submit answer", SKIP, "No question_id from start"))
        results.append(("Complete session", SKIP, "No question_id"))
        results.append(("GET session details", SKIP, "No question_id"))
        print(f"{SKIP}  Submit answer - no question_id returned")
    else:
        for label in ["Submit answer", "Complete session", "GET session"]:
            results.append((label, SKIP, "Interview start failed"))
else:
    for label in ["Interview start", "Submit answer", "Complete session", "GET session"]:
        results.append((label, SKIP, "No profile"))
        print(f"{SKIP}  {label}")

# ----------------------------------------------------------
# 8. ANALYTICS
# ----------------------------------------------------------
section("8. Analytics dashboard")
if profile_id:
    try:
        r = requests.get(f"{BASE}/analytics/dashboard", params={"user_id": profile_id}, timeout=TIMEOUT)
        check("Analytics dashboard returns 200", r.status_code == 200, str(r.status_code))
        if r.status_code == 200:
            data = r.json()
            check("Has total_sessions", "total_sessions" in data)
            check("Has recent_sessions", "recent_sessions" in data or "session_history" in data)
        else:
            print(f"  Response: {r.text[:300]}")
    except Exception as e:
        check("Analytics dashboard", False, str(e))

    try:
        r = requests.get(f"{BASE}/analytics/skill-gaps", params={"user_id": profile_id}, timeout=TIMEOUT)
        check("Skill gaps returns 200", r.status_code == 200, str(r.status_code))
    except Exception as e:
        check("Skill gaps", False, str(e))

    try:
        r = requests.get(f"{BASE}/analytics/performance", params={"user_id": profile_id}, timeout=TIMEOUT)
        check("Performance returns 200", r.status_code == 200, str(r.status_code))
    except Exception as e:
        check("Performance analytics", False, str(e))

    try:
        r = requests.get(f"{BASE}/analytics/history", params={"user_id": profile_id}, timeout=TIMEOUT)
        check("Interview history returns 200", r.status_code == 200, str(r.status_code))
        if r.status_code == 200:
            data = r.json()
            check("History is list or has sessions", isinstance(data, list) or "sessions" in data)
    except Exception as e:
        check("Interview history", False, str(e))
else:
    for label in ["Analytics dashboard", "Skill gaps", "Performance analytics", "Interview history"]:
        results.append((label, SKIP, "No profile"))
        print(f"{SKIP}  {label}")

# ----------------------------------------------------------
# 9. ROADMAP
# ----------------------------------------------------------
section("9. Personalized learning roadmap")
if profile_id:
    try:
        # /api/v1/roadmap/generate is POST with query param user_id
        r = requests.post(
            f"{BASE}/roadmap/generate",
            params={"user_id": profile_id},
            timeout=AI_TIMEOUT
        )
        check("Roadmap generate returns 2xx", r.status_code in (200, 201), str(r.status_code))
        if r.status_code in (200, 201):
            data = r.json()
            items = data.get("items") or data.get("roadmap") or []
            check("Roadmap has items", len(items) > 0, f"{len(items)} items")
            check("mock_mode=false", data.get("mock_mode") is False, str(data.get("mock_mode")))
        else:
            print(f"  Response: {r.text[:400]}")
    except Exception as e:
        check("Roadmap generation", False, str(e))

    try:
        r = requests.get(f"{BASE}/roadmap", params={"user_id": profile_id}, timeout=TIMEOUT)
        check("GET roadmap returns 200", r.status_code == 200, str(r.status_code))
        if r.status_code == 200:
            data = r.json()
            check("Roadmap response has items", "items" in data)
    except Exception as e:
        check("GET roadmap", False, str(e))
else:
    results.append(("Roadmap generation", SKIP, "No profile"))
    results.append(("GET roadmap", SKIP, "No profile"))
    print(f"{SKIP}  Roadmap - no profile")

# ----------------------------------------------------------
# SUMMARY
# ----------------------------------------------------------
section("SUMMARY")
total = len(results)
passed = sum(1 for _, s, _ in results if s == PASS)
failed = sum(1 for _, s, _ in results if s == FAIL)
skipped = sum(1 for _, s, _ in results if s == SKIP)

print(f"\nTotal: {total}  |  Passed: {passed}  |  Failed: {failed}  |  Skipped: {skipped}")
print()

if failed:
    print("FAILURES:")
    for label, status, detail in results:
        if status == FAIL:
            print(f"  {status}  {label}" + (f" - {detail}" if detail else ""))
    print()

print("Full results:")
for label, status, detail in results:
    print(f"  {status}  {label}" + (f" - {detail}" if detail else ""))

sys.exit(0 if failed == 0 else 1)
