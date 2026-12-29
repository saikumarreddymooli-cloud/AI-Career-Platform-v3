# CareerPilot update notes (v2.0)

## Main fix: Skill Assessment now tests every skill found in the resume
- New `backend/skill_bank.py`: a test for all 234 detectable skills (hand-written questions for ~45 common skills + generated concept questions for every other skill). Each test has 5-13 questions. Skills like Java, React, Flask, Machine Learning, Pandas, Kubernetes etc. were untestable before.
- Skill Assessment page lists all resume skills as clickable chips with their score/level after testing. Levels: Beginner / Intermediate / Strong. Answer review shows correct answers. "Next skill" button.
- Clicking any skill in Resume Analysis or Skill Gap opens its test.

## Other bugs fixed
- Resume page always showed "Experience 0 years / Education Not detected" (field names mismatched).
- Interview Prep only worked for 6 roles (404 for the other 629). Now works for all 635 roles (technical + behavioral), with sample answers and fairer scoring; score shown as % (was "85/10").
- Learning Roadmap was empty for most roles. Now phased (Week 1-2 / 3-4 / 5) from the skill gap, for any skill.
- Career Fit used only 6 legacy roles; now uses all 635 roles, top 5 with a reason.
- Skill Gap: Matched / Needs practice / Missing columns; broad skills (Programming, Cloud Computing, Database Management, Security Fundamentals) are matched via specific ones.
- Role assessments are balanced across the role's skills (10 questions each).
- False skill detection fixed ("go ahead", "R&D", "excel in" no longer create Go/R/Excel).
- Dashboard cards (Resume Score, Assessment Score, Top Fit, Matched Jobs) + Next Recommended Action; sample-resume button; resume score, strengths, missing sections/keywords.
- Job Matcher: matching/missing keywords + quick resume tip.
- History: dates, average score, top fit, view details. Database path no longer depends on the folder you start from.
- Backend status indicator is live; session survives page refresh.
- Tesseract path only set if it exists (backend starts without OCR).

## Tested
All 234 skill tests, all 635 role tests and interview sets, and every page were exercised in a real browser (Chromium) against the backend code.
Not possible here: running real FastAPI/uvicorn (no internet), so test once on your PC with the commands in README.md.
