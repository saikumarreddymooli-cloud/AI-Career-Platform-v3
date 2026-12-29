# CareerPilot — AI Career Platform

CareerPilot analyzes a candidate's resume, identifies skills, recommends career paths, compares a candidate's skills with role requirements, and provides assessments and learning support.

## Main user journey

1. Upload and analyze a resume.
2. Review extracted skills and resume-based career recommendations.
3. Browse all career categories or search across the role catalogue.
4. Select a career role and review matched and missing skills.
5. Complete the role's 10-question assessment.
6. Complete the role assessment and review your overall score, skill-by-skill results, strengths, missing resume skills, and recommended improvements.
7. Paste a job description or upload a PDF, DOCX, TXT, RTF, or ODT file to compare its detected skills with your resume.

## Current catalogue

- 16 technology career categories.
- 635 distinct career role profiles.
- Skill assessments for all 234 detectable skills (every skill found in a resume can be tested).
- Curated category-level assessment questions for all 16 categories.
- Exactly 10 questions are assembled for every role in the current role catalogue.

The role catalogue describes career paths, not verified live vacancies. `backend/datasets/job_listings.json` is intentionally empty and clearly labels sample opportunities as unverified. Do not present these role profiles as real employer vacancies.

## Backend setup (Windows PowerShell)

Open PowerShell in the backend folder:

```powershell
cd P:\AI-Career-Platform\backend
py -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

If PowerShell blocks activation, use the virtual-environment interpreter directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

## Frontend setup (second PowerShell window)

```powershell
cd P:\AI-Career-Platform\frontend
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173/

For a production build, run `npm.cmd run build`. Vite writes the output to `frontend/dist/`.

## Important dataset files

- `backend/datasets/job_categories.json` — category names and role counts.
- `backend/datasets/job_roles.json` — role profiles and required skills.
- `backend/datasets/technical_skills.json` — skill catalogue and aliases.
- `backend/datasets/job_skill_mapping.json` — role-to-skill mapping.
- `backend/datasets/role_assessment_questions.json` — category-specific question banks used to build role assessments.
- `backend/datasets/job_listings.json` — placeholder for future verified vacancy integration.

## Job description matching

The Job Matcher accepts pasted job-description text or an uploaded PDF, DOCX, TXT, RTF, or ODT file (maximum 10 MB). It lists detected matched skills, detected missing skills, and a practical next action for each missing skill. Skill extraction depends on the known skills and aliases in the catalogue; review the extracted lists for wording the detector may not recognize.

## Assessment behavior

Role assessments combine matching supported skill-bank questions, category-specific questions, and general role-readiness questions. The API assembles exactly 10 questions for each of the 635 roles in the current catalogue. Some role tests may share foundational questions; the catalogue is not claiming 635 entirely unique 10-question exams. A future release should add dedicated role-level question banks and difficulty levels.

## Scope limitations

- Live job vacancies, employer names, salaries, and application links are not connected.
- Role recommendations are based on overlap between resume-detected skills and role skill profiles; they are not a hiring or eligibility guarantee.
- OCR requires a local Tesseract installation for image-based resumes. Update the configured Tesseract path in `backend/main.py` if its installation location differs.
- The uploaded archive included Windows virtual-environment and frontend dependency folders. They are not required in the clean source ZIP; reinstall dependencies using the commands above.
