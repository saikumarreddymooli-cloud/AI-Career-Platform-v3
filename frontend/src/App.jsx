import { useEffect, useMemo, useState } from "react";

import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const SESSION_KEY = "careerpilot-session-v3";

const EXTENSIONS = [".pdf", ".docx", ".txt", ".odt", ".rtf", ".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"];

const levelClass = (level) => {
  const value = String(level || "").toLowerCase();
  if (value === "strong" || value === "advanced" || value === "excellent") return "lvl lvl-strong";
  if (value === "intermediate" || value === "good" || value === "developing") return "lvl lvl-mid";
  return "lvl lvl-low";
};

const fitLevel = (score) => (score >= 80 ? "Strong" : score >= 50 ? "Intermediate" : "Beginner");

const readSession = () => {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) || "{}") || {};
  } catch {
    return {};
  }
};

const formatDate = (value) => {
  if (!value) return "Earlier";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Earlier" : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
};

const SectionTitle = ({ number, title, text }) => (
  <div className="section-title"><span>{number}</span><div><h2>{title}</h2><p>{text}</p></div></div>
);

const Pill = ({ children, onClick, title }) =>
  onClick ? <button type="button" className="pill pill-button" onClick={onClick} title={title}>{children}</button> : <span className="pill">{children}</span>;

function groupRolesByCategory(roles, search = "") {
  const query = search.trim().toLowerCase();
  const groups = {};
  roles.forEach((role) => {
    const category = role.category || "Other roles";
    if (query && !role.title.toLowerCase().includes(query) && !category.toLowerCase().includes(query)) return;
    (groups[category] ||= []).push(role);
  });
  return Object.entries(groups);
}

function App() {
  const saved = useMemo(readSession, []);

  const [section, setSection] = useState(saved.analysis ? saved.section || "dashboard" : "resume");
  const [file, setFile] = useState(null);
  const [analysis, setAnalysis] = useState(saved.analysis || null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [backendOnline, setBackendOnline] = useState(null);

  const [careerRecommendations, setCareerRecommendations] = useState(saved.careerRecommendations || []);
  const [selectedRole, setSelectedRole] = useState(saved.selectedRole || "");
  const [skillGap, setSkillGap] = useState(null);
  const [roadmap, setRoadmap] = useState(saved.roadmap || []);
  const [roadmapPhases, setRoadmapPhases] = useState(saved.roadmapPhases || []);
  const [roadmapChecked, setRoadmapChecked] = useState(saved.roadmapChecked || {});
  const [roadmapMessage, setRoadmapMessage] = useState("");

  const [roleInput, setRoleInput] = useState(saved.selectedRole || "");
  const [roleSeed, setRoleSeed] = useState(0);
  const [assessmentSkill, setAssessmentSkill] = useState("");
  const [assessmentMode, setAssessmentMode] = useState("skill");
  const [assessmentRole, setAssessmentRole] = useState("");
  const [assessmentQuestions, setAssessmentQuestions] = useState([]);
  const [assessmentAnswers, setAssessmentAnswers] = useState({});
  const [assessmentResult, setAssessmentResult] = useState(null);
  const [assessmentMessage, setAssessmentMessage] = useState("");
  const [assessmentBusy, setAssessmentBusy] = useState(false);
  const [assessmentResults, setAssessmentResults] = useState(saved.assessmentResults || []);
  const [assessmentDetails, setAssessmentDetails] = useState([]);

  const [jobs, setJobs] = useState([]);
  const [jobMessage, setJobMessage] = useState("");
  const [jobsBusy, setJobsBusy] = useState(false);
  const [jobCategories, setJobCategories] = useState([]);
  const [selectedJobCategory, setSelectedJobCategory] = useState("");
  const [jobRoles, setJobRoles] = useState([]);
  const [selectedJobRole, setSelectedJobRole] = useState("");
  const [showingAllRoles, setShowingAllRoles] = useState(false);
  const [jobRoleSearch, setJobRoleSearch] = useState("");
  const [jobExperience, setJobExperience] = useState("Any experience");


  const [interviewRole, setInterviewRole] = useState("");
  const [interviewType, setInterviewType] = useState("All");
  const [interviewQuestions, setInterviewQuestions] = useState([]);
  const [interviewAnswers, setInterviewAnswers] = useState({});
  const [interviewResults, setInterviewResults] = useState({});
  const [interviewSamples, setInterviewSamples] = useState({});
  const [interviewMessage, setInterviewMessage] = useState("");
  const [interviewBusy, setInterviewBusy] = useState(false);
  const [evaluating, setEvaluating] = useState({});

  const [history, setHistory] = useState([]);
  const [historyMessage, setHistoryMessage] = useState("");
  const [historyBusy, setHistoryBusy] = useState(false);
  const [savingHistory, setSavingHistory] = useState(false);
  const [openHistoryId, setOpenHistoryId] = useState(null);

  // ---------- helpers ----------
  const api = async (path, options = {}) => {
    try {
      return await fetch(`${API}${path}`, options);
    } catch {
      setBackendOnline(false);
      throw new Error(`Cannot reach the CareerPilot backend at ${API}. Start it with: python -m uvicorn main:app --reload`);
    }
  };

  const supportedSkills = useMemo(() => new Map(assessmentDetails.map((item) => [item.skill.toLowerCase(), item])), [assessmentDetails]);

  // Every skill found in the resume that has a test (the backend now has a test for every detectable skill).
  const resumeTestSkills = useMemo(() => {
    const seen = new Set();
    const list = [];
    (analysis?.skills || []).forEach((skill) => {
      const key = String(skill).toLowerCase();
      if (seen.has(key)) return;
      if (supportedSkills.size && !supportedSkills.has(key)) return;
      seen.add(key);
      list.push(skill);
    });
    return list;
  }, [analysis, supportedSkills]);

  const testedMap = useMemo(() => {
    const map = new Map();
    assessmentResults.forEach((item) => map.set(String(item.skill).toLowerCase(), item));
    return map;
  }, [assessmentResults]);

  const untestedSkills = resumeTestSkills.filter((skill) => !testedMap.has(skill.toLowerCase()));
  const averageAssessment = assessmentResults.length
    ? Math.round(assessmentResults.reduce((sum, item) => sum + Number(item.score || 0), 0) / assessmentResults.length)
    : null;
  const topFit = careerRecommendations[0];
  const matchedJobCount = careerRecommendations.filter((item) => item.match_percentage >= 50).length;

  const visibleJobRoles = useMemo(() => {
    const query = jobRoleSearch.trim().toLowerCase();
    const filtered = !query ? jobRoles : jobRoles.filter((role) => role.title.toLowerCase().includes(query) || role.category.toLowerCase().includes(query) || (role.skills || []).some((skill) => skill.toLowerCase().includes(query)));
    const userSkills = new Set((analysis?.skills || []).map((skill) => String(skill).toLowerCase()));
    return filtered.map((role) => {
      if (Number.isFinite(role.match_percentage)) return role;
      const required = role.skills || [];
      const matched = required.filter((skill) => userSkills.has(String(skill).toLowerCase()));
      return { ...role, match_percentage: required.length ? Math.round((matched.length / required.length) * 100) : 0 };
    });
  }, [jobRoles, jobRoleSearch, analysis]);


  // ---------- resume ----------
  const loadCareerRecommendations = async (resumeText, results = assessmentResults) => {
    const form = new FormData();
    form.append("resume_text", resumeText);
    form.append("assessment_results", JSON.stringify(results));
    const response = await api("/career-recommendations", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to load career recommendations.");
    setCareerRecommendations(data.recommendations || []);
    return data;
  };

  const analyzeResume = async (chosenFile = file) => {
    if (!chosenFile) return setMessage("Please select a resume first.");
    setBusy(true); setMessage("");
    try {
      const form = new FormData(); form.append("file", chosenFile);
      const response = await api("/upload-resume", { method: "POST", body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Resume analysis failed.");
      setAnalysis(data);
      setAssessmentResults([]); setAssessmentResult(null); setAssessmentQuestions([]); setSkillGap(null);
      setRoadmap([]); setRoadmapPhases([]); setJobs([]); setSelectedRole("");
      setAssessmentMode("skill"); setAssessmentAnswers({}); setRoleInput(""); setInterviewRole(""); setInterviewQuestions([]); setRoadmapChecked({});
      await loadCareerRecommendations(data.extracted_text, []);
    } catch (e) { setMessage(e.message); }
    finally { setBusy(false); }
  };

  // ---------- skill assessment ----------
  const resetAssessment = () => {
    setAssessmentResult(null); setAssessmentAnswers({}); setAssessmentQuestions([]); setAssessmentMessage("");
  };

  const readSeen = (key) => { try { return JSON.parse(localStorage.getItem(key)) || []; } catch { return []; } };
  const writeSeen = (key, ids) => { try { localStorage.setItem(key, JSON.stringify(ids.slice(-60))); } catch { /* optional */ } };
  const postJson = async (path, body) => {
    const response = await api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Request failed.");
    return data;
  };

  const loadResumeTest = async () => {
    if (!analysis?.skills?.length) return;
    setAssessmentMode("skill");
    setAssessmentBusy(true); resetAssessment();
    try {
      const seen = readSeen("cp-seen-test");
      const data = await postJson("/resume-assessment", { skills: analysis.skills, seen });
      const ids = data.questions.map((q) => q.id);
      writeSeen("cp-seen-test", [...seen.filter((id) => !ids.includes(id)), ...ids]);
      setAssessmentQuestions(data.questions);
    } catch (e) { setAssessmentMessage(e.message); }
    finally { setAssessmentBusy(false); }
  };

  const submitAssessment = async () => {
    if (!assessmentQuestions.length) return setAssessmentMessage("Load an assessment first.");
    const unanswered = assessmentQuestions.filter((q) => !assessmentAnswers[String(q.id)]);
    if (unanswered.length) return setAssessmentMessage(`Please answer all questions. ${unanswered.length} remaining.`);
    setAssessmentBusy(true);
    setAssessmentMessage("Submitting your answers and calculating your result...");
    try {
      const assessmentPath = assessmentMode === "role"
        ? `/job-role-assessment/${encodeURIComponent(assessmentRole)}/submit?seed=${roleSeed}`
        : "/resume-assessment/submit";
      const response = await api(assessmentPath, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(assessmentMode === "role" ? assessmentAnswers : { answers: assessmentAnswers }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Assessment submission failed.");

      // Show the result first; refreshing other screens must never hide it.
      setAssessmentResult(data);
      setAssessmentMessage("Your assessment result is ready.");

      const roleSkills = (jobRoles.find((r) => r.title === assessmentRole)?.skills || []).map((x) => x.toLowerCase());
      const tested = (data.skill_breakdown || [])
        .filter((item) => assessmentMode !== "role" || roleSkills.includes(item.skill.toLowerCase()))
        .map((item) => ({ skill: item.skill, score: item.score, level: fitLevel(item.score) }));
      const updated = [...assessmentResults.filter((item) => !tested.some((n) => n.skill.toLowerCase() === String(item.skill).toLowerCase())), ...tested];
      setRoadmap([]); setRoadmapPhases([]); setRoadmapChecked({});
      setAssessmentResults(updated);
      const refreshTasks = [];
      if (analysis?.extracted_text) refreshTasks.push(loadCareerRecommendations(analysis.extracted_text, updated));
      const roleForGap = assessmentMode === "role" ? assessmentRole : selectedRole;
      if (roleForGap && analysis?.skills?.length) refreshTasks.push(loadSkillGap(roleForGap, updated));
      await Promise.allSettled(refreshTasks);
    } catch (e) {
      setAssessmentMessage(e.message || "Assessment submission failed. Please try again.");
    } finally {
      setAssessmentBusy(false);
    }
  };

  // ---------- skill gap & roadmap ----------
  const loadSkillGap = async (role = selectedRole, results = assessmentResults) => {
    if (!analysis?.skills?.length) return setMessage("Analyze a resume first.");
    if (!role) return setMessage("Select a target career role first.");
    try {
      const response = await api("/career-skill-gap", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ resume_skills: analysis.skills, target_role: role, assessment_results: results }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to calculate skill gap.");
      setSkillGap(data); return data;
    } catch (e) { setMessage(e.message); }
  };

  const chooseRole = async (role) => {
    setSelectedRole(role);
    setSkillGap(null); setRoadmap([]); setRoadmapPhases([]); setRoadmapMessage("");
    if (role) await loadSkillGap(role);
  };

  const generateRoadmap = async () => {
    if (!analysis?.skills?.length) return setRoadmapMessage("Analyze your resume first.");
    if (!selectedRole) return setRoadmapMessage("Select a target career role first.");
    setBusy(true); setRoadmapMessage("");
    try {
      const gap = (skillGap && skillGap.target_role === selectedRole ? skillGap : null) || await loadSkillGap(selectedRole);
      const response = await api("/learning-roadmap", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          skills: analysis.skills,
          target_role: selectedRole,
          missing_skills: gap?.missing_skills || [],
          skills_to_improve: gap?.skills_to_improve || [],
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to generate roadmap.");
      setRoadmap(data.roadmap || []); setRoadmapPhases(data.phases || []); setRoadmapChecked({});
      setRoadmapMessage(data.message || "Personalized roadmap generated from your skill gap.");
    } catch (e) { setRoadmapMessage(e.message); }
    finally { setBusy(false); }
  };

  const loadCareerCategories = async () => {
    try {
      const response = await api("/career-categories");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load career categories.");
      setJobCategories(data.categories || []);
    } catch (e) {
      setJobMessage(e.message);
    }
  };

  const requestRoleBrowse = async ({ category = selectedJobCategory, role = selectedJobRole } = {}) => {
    setJobsBusy(true);
    setJobMessage("");
    try {
      const response = await api("/browse-jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          category,
          target_role: role,
          experience: jobExperience,
          skills: analysis?.skills || [],
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load career roles.");
      setJobs(data.roles || []);
      if (!role) setJobRoles(data.roles || []);
      setJobMessage(data.notice || `${data.total_roles || 0} career roles found.`);
    } catch (e) {
      setJobMessage(e.message);
      setJobs([]);
    } finally {
      setJobsBusy(false);
    }
  };

  const loadJobs = async () => {
    if (selectedJobRole) return requestRoleBrowse({ category: selectedJobCategory, role: selectedJobRole });
    return requestRoleBrowse({ category: selectedJobCategory, role: "" });
  };

  const chooseJobCategory = async (category) => {
    setSelectedJobCategory(category);
    setSelectedJobRole("");
    setShowingAllRoles(false);
    setJobRoleSearch("");
    setJobs([]);
    setJobMessage("");
    try {
      const response = await api(`/career-roles?category=${encodeURIComponent(category)}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load roles.");
      setJobRoles(data.roles || []);
      await requestRoleBrowse({ category, role: "" });
    } catch (e) {
      setJobMessage(e.message);
    }
  };

  const showAllCareerRoles = async () => {
    setSelectedJobCategory("");
    setSelectedJobRole("");
    setShowingAllRoles(true);
    setJobRoleSearch("");
    try {
      const response = await api("/career-roles");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load roles.");
      setJobRoles(data.roles || []);
      await requestRoleBrowse({ category: "", role: "" });
    } catch (e) {
      setJobMessage(e.message);
    }
  };

  const viewCareerRole = async (role) => {
    setSelectedJobRole(role.title);
    await requestRoleBrowse({ category: role.category || selectedJobCategory, role: role.title });
  };

  const backToJobRoles = async () => {
    setSelectedJobRole("");
    await requestRoleBrowse({ category: selectedJobCategory, role: "" });
  };


  const startRoleAssessment = async (roleTitle) => {
    if (!analysis?.skills?.length) {
      setJobMessage("Upload and analyze your resume first. Then choose a job role to take its assessment.");
      setSection("resume");
      return;
    }
    const seed = Math.floor(Math.random() * 1000000);
    setRoleSeed(seed);
    if (roleTitle !== selectedRole) chooseRole(roleTitle);
    setRoleInput(roleTitle);
    setAssessmentMode("role");
    setAssessmentRole(roleTitle);
    setAssessmentSkill("");
    setAssessmentQuestions([]);
    setAssessmentAnswers({});
    setAssessmentResult(null);
    setAssessmentMessage("");
    setSection("assessment");
    setAssessmentBusy(true);
    try {
      const response = await api(`/job-role-assessment/${encodeURIComponent(roleTitle)}?seed=${seed}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load job assessment.");
      setAssessmentQuestions(data.questions || []);
      setAssessmentMessage(`${data.question_count || 0} questions loaded for ${roleTitle}.`);
    } catch (e) {
      setAssessmentMessage(e.message);
    } finally {
      setAssessmentBusy(false);
    }
  };



  const findRole = (text) => jobRoles.find((r) => r.title.toLowerCase() === text.trim().toLowerCase());

  // ---------- interview ----------
  const loadInterview = async (role = selectedRole, type = interviewType) => {
    if (!role) return;
    setInterviewRole(role);
    setInterviewBusy(true); setInterviewMessage(""); setInterviewQuestions([]); setInterviewAnswers({}); setInterviewResults({}); setInterviewSamples({});
    try {
      const key = `cp-seen-interview-${role}`;
      const seen = readSeen(key);
      const data = await postJson("/interview-preparation", { target_role: role, type: type === "All" ? "" : type, seen });
      const ids = data.questions.map((q) => q.id);
      writeSeen(key, [...seen.filter((id) => !ids.includes(id)), ...ids].slice(-20));
      setInterviewQuestions(data.questions);
    } catch (e) { setInterviewMessage(e.message); }
    finally { setInterviewBusy(false); }
  };

  const evaluateInterview = async (id) => {
    const answer = interviewAnswers[id] || "";
    if (!answer.trim()) return setInterviewMessage("Write an answer before evaluating it.");
    setEvaluating((x) => ({ ...x, [id]: true })); setInterviewMessage("");
    try {
      const response = await api("/interview-answer", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_role: interviewRole, question_id: id, answer }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to evaluate answer.");
      setInterviewResults((x) => ({ ...x, [id]: data }));
    } catch (e) { setInterviewMessage(e.message); }
    finally { setEvaluating((x) => ({ ...x, [id]: false })); }
  };

  const toggleSample = async (id) => {
    if (interviewSamples[id]) return setInterviewSamples((x) => ({ ...x, [id]: null }));
    try {
      const response = await api("/interview-answer", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_role: interviewRole, question_id: id, reveal: true }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load the sample answer.");
      setInterviewSamples((x) => ({ ...x, [id]: data }));
    } catch (e) { setInterviewMessage(e.message); }
  };

  // ---------- history ----------
  const loadHistory = async () => {
    setHistoryBusy(true); setHistoryMessage("");
    try {
      const response = await api("/career-history"); const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load career history.");
      setHistory(data.history || []);
    } catch (e) { setHistoryMessage(e.message); }
    finally { setHistoryBusy(false); }
  };

  const saveHistory = async () => {
    if (!analysis) return setHistoryMessage("Analyze a resume before saving career history.");
    setSavingHistory(true); setHistoryMessage("");
    try {
      const response = await api("/career-history", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_name: analysis.filename,
          skills: analysis.skills || [],
          career_recommendations: careerRecommendations.slice(0, 5),
          target_role: selectedRole,
          assessment_results: assessmentResults,
          roadmap,
          job_recommendations: roleMatch != null ? [{ title: selectedRole, match_percentage: roleMatch, matched_skills: skillGap.matched_skills, missing_skills: skillGap.missing_skills }] : [],
          interview_results: Object.entries(interviewResults).map(([question_id, result]) => ({ question_id, role: interviewRole, score: result.score, level: result.level })),
        }),
      });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Unable to save history.");
      setHistoryMessage("Career journey saved.");
      await loadHistory();
      return data;
    } catch (e) { setHistoryMessage(e.message); }
    finally { setSavingHistory(false); }
  };

  const deleteHistory = async (id) => {
    try {
      const response = await api(`/career-history/${id}`, { method: "DELETE" });
      if (!response.ok) { const data = await response.json(); throw new Error(data.detail || "Delete failed."); }
      setHistory((x) => x.filter((item) => item.id !== id));
    } catch (e) { setHistoryMessage(e.message); }
  };

  // ---------- effects ----------
  useEffect(() => {
    if (assessmentResult && section === "assessment") {
      requestAnimationFrame(() => document.getElementById("assessment-result")?.scrollIntoView({ behavior: "smooth", block: "start" }));
    }
  }, [assessmentResult, section]);

  useEffect(() => {
    const ping = () => fetch(`${API}/health`).then((r) => setBackendOnline(r.ok)).catch(() => setBackendOnline(false));
    ping();
    const timer = setInterval(ping, 15000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!backendOnline) return;
    loadHistory();
    loadCareerCategories();
    api("/assessment-skills").then((response) => response.json()).then((data) => {
      if (Array.isArray(data.details)) setAssessmentDetails(data.details);
    }).catch(() => {});
    api("/career-roles").then((response) => response.json()).then((data) => {
      if (Array.isArray(data.roles)) setJobRoles(data.roles);
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [backendOnline === true]);

  useEffect(() => {
    setMessage("");
    window.scrollTo({ top: 0 });
  }, [section]);

  useEffect(() => {
    if (!backendOnline || !analysis) return;
    if (section === "assessment" && assessmentMode === "skill" && !assessmentQuestions.length) loadResumeTest();
    if (["gap", "matcher"].includes(section) && selectedRole && !skillGap) loadSkillGap(selectedRole);
    if (section === "roadmap" && selectedRole && !roadmap.length) generateRoadmap();
    if (section === "interview" && selectedRole && (interviewRole !== selectedRole || !interviewQuestions.length)) loadInterview(selectedRole);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [section, assessmentMode, backendOnline, analysis, selectedRole]);

  useEffect(() => {
    try {
      localStorage.setItem(SESSION_KEY, JSON.stringify({ analysis, assessmentResults, selectedRole, careerRecommendations, section, roadmap, roadmapPhases, roadmapChecked }));
    } catch { /* storage is optional */ }
  }, [analysis, assessmentResults, selectedRole, careerRecommendations, section, roadmap, roadmapPhases, roadmapChecked]);

  // ---------- dashboard next action ----------
  const nextAction = (() => {
    if (!analysis) return { label: "Upload your resume", text: "Start by analyzing your resume so CareerPilot can find your skills.", go: () => setSection("resume") };
    if (!assessmentResults.length) return { label: "Continue Skill Assessment", text: `Test your resume skills. ${untestedSkills.length} skills are waiting for a test.`, go: () => setSection("assessment") };
    if (!selectedRole) return { label: "Choose a target role", text: "Type the job role you want in Career Fit.", go: () => setSection("career") };
    if (!skillGap) return { label: "View Skill Gap", text: `See how your skills compare with ${selectedRole}.`, go: () => { setSection("gap"); loadSkillGap(selectedRole); } };
    if (!roadmap.length) return { label: "Generate Learning Roadmap", text: "Turn your skill gap into a step-by-step plan.", go: () => setSection("roadmap") };
    return { label: "Practice interview questions", text: `Prepare for ${selectedRole} interviews.`, go: () => { setInterviewRole(selectedRole); setSection("interview"); } };
  })();

  const nav = [
    ["dashboard", "Dashboard"], ["resume", "Resume Analysis"], ["assessment", "Skill Assessment"],
    ["career", "Career Fit"], ["gap", "Skill Gap"], ["roadmap", "Learning Roadmap"],
    ["jobs", "Career Categories & Jobs"], ["matcher", "Job Matcher"], ["interview", "Interview Prep"], ["history", "Career History"],
  ];

  const roleSelect = (value, onChange) => (
    <select value={value} onChange={(e) => onChange(e.target.value)} aria-label="Job role">
      <option value="">Select job role</option>
      {groupRolesByCategory(jobRoles).map(([category, roles]) => <optgroup label={category} key={category}>{roles.map((role) => <option key={role.title} value={role.title}>{role.title}</option>)}</optgroup>)}
    </select>
  );

  const review = analysis?.review;
  const roleTests = (skillGap?.matched_skills || []).concat(skillGap?.missing_skills || []).map((x) => testedMap.get(x.toLowerCase())).filter(Boolean);
  const roleMatch = !skillGap || skillGap.target_role !== selectedRole ? null : roleTests.length
    ? Math.round(skillGap.match_percentage * 0.7 + (roleTests.reduce((n, t) => n + t.score, 0) / roleTests.length) * 0.3)
    : Math.round(skillGap.match_percentage);
  const step = nav.findIndex(([id]) => id === section);
  const goTo = (id) => { if (id === "assessment" && assessmentMode === "role") { setAssessmentMode("skill"); resetAssessment(); } setSection(id); };
  const targetBar = selectedRole
    ? <div className="toolbar"><strong>Target role: {selectedRole}</strong><button className="text-button" onClick={() => setSection("career")}>Change role</button></div>
    : <div className="empty">Choose your role first. <button className="text-button" onClick={() => setSection("career")}>Go to Career Fit</button></div>;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">CP</div><div><strong>CareerPilot</strong><small>AI Career Platform</small></div></div>
        <nav>{nav.map(([id, label]) => <button key={id} className={section === id ? "nav-item active" : "nav-item"} onClick={() => goTo(id)}>{label}</button>)}</nav>
        <div className="sidebar-bottom"><small>Final Year Project</small><strong>Career development assistant</strong></div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div><span className="eyebrow">CAREERPILOT</span><h1>Build your career with AI</h1></div>
          <div className={`status-dot ${backendOnline ? "online" : backendOnline === false ? "offline" : ""}`}><i /> {backendOnline ? "Backend connected" : backendOnline === false ? "Backend offline" : "Connecting..."}</div>
        </header>

        {backendOnline === false && <div className="global-message cp-error">The backend is not running at {API}. Open a terminal in the <b>backend</b> folder and run: <code>python -m uvicorn main:app --reload</code></div>}
        {message && <div className="global-message">{message}</div>}

        {section === "dashboard" && <>
          <section className="hero-card">
            <div>
              <span className="eyebrow">YOUR CAREER JOURNEY</span>
              <h2>{analysis ? "Here is where you stand." : "From resume to your next opportunity."}</h2>
              <p>{nextAction.text}</p>
              <button className="primary" onClick={nextAction.go}>{nextAction.label}</button>
            </div>
            <div className="journey"><div>01 Resume</div><div>02 Skills</div><div>03 Career</div><div>04 Jobs</div><div>05 Interview</div></div>
          </section>

          <div className="stats-grid">
            <div><b>{analysis?.resume_score != null ? `${analysis.resume_score}/100` : "—"}</b><span>Resume score</span></div>
            <div><b>{averageAssessment != null ? `${averageAssessment}%` : "—"}</b><span>Assessment score{assessmentResults.length ? ` (${assessmentResults.length} skills)` : ""}</span></div>
            <div><b>{topFit ? `${topFit.match_percentage}%` : "—"}</b><span>{topFit ? `Top domain: ${topFit.role}` : "Top domain"}</span></div>
            <div><b>{careerRecommendations.length ? matchedJobCount : "—"}</b><span>Matched domains (50%+)</span></div>
          </div>

          <section className="panel">
            <SectionTitle number="01" title="Current profile" text="Your latest analyzed resume profile." />
            {analysis ? <div className="profile-grid">
              <div><small>Resume</small><strong>{analysis.filename}</strong></div>
              <div><small>Candidate type</small><strong>{analysis.profile?.candidate_type || "Not detected"}</strong></div>
              <div><small>Skills detected</small><strong>{analysis.skill_count}</strong></div>
              <div><small>Skills tested</small><strong>{assessmentResults.length} of {resumeTestSkills.length}</strong></div>
            </div> : <div className="empty">No resume analyzed yet. Start with Resume Analysis.</div>}
          </section>
        </>}

        {section === "resume" && <section className="panel">
          <SectionTitle number="01" title="Resume Analysis" text="Upload your resume and extract your career profile." />
          <div className="upload-box">
            <input id="resume" type="file" accept={EXTENSIONS.join(",")} onChange={(e) => setFile(e.target.files?.[0] || null)} />
            <label htmlFor="resume"><div className="upload-icon">↑</div><strong>{file ? file.name : "Choose your resume"}</strong><span>PDF, DOCX, TXT, RTF, ODT or image</span></label>
            <button className="primary" disabled={!file || busy} onClick={() => analyzeResume()}>{busy ? "Analyzing..." : "Analyze Resume"}</button>
          </div>

          {analysis && <>
            <div className="result-card">
              <h3>Profile extracted</h3>
              <div className="profile-grid">
                <div><small>Resume score</small><strong>{analysis.resume_score ?? "—"} / 100 {review?.grade ? `· ${review.grade}` : ""}</strong></div>
                <div><small>Candidate</small><strong>{analysis.profile?.candidate_type}</strong></div>
                <div><small>Education</small><strong>{analysis.profile?.has_education ? "Detected" : "Not detected"}</strong></div>
                <div><small>Experience</small><strong>{analysis.profile?.years_of_experience ? `${analysis.profile.years_of_experience} years` : analysis.profile?.has_internship ? "Internship" : "None stated"}</strong></div>
              </div>
              <h4>Skills found ({analysis.skill_count})</h4>
              <div className="pill-list">{analysis.skills?.length ? analysis.skills.map((s) => <Pill key={s}>{s}{testedMap.has(s.toLowerCase()) ? ` · ${testedMap.get(s.toLowerCase()).score}%` : ""}</Pill>) : <span className="muted-text">No known skills were found. Add a Skills section with technologies you use.</span>}</div>
              <button className="primary" onClick={() => goTo("assessment")}>Test my resume skills</button>
            </div>

            {review && <div className="gap-grid">
              <div className="result-card"><h3>Strengths</h3><ul className="cp-list">{review.strengths.map((item) => <li key={item}>{item}</li>)}</ul>
                {review.experience_highlights?.length > 0 && <><h4>Experience highlights</h4><ul className="cp-list">{review.experience_highlights.map((item) => <li key={item}>{item}</li>)}</ul></>}</div>
              <div className="result-card"><h3>Missing sections</h3>{review.missing_sections.length ? <ul className="cp-list">{review.missing_sections.map((item) => <li key={item}>{item}</li>)}</ul> : <span className="muted-text">All key sections are present.</span>}
                <h4>Missing keywords for your best-fit roles</h4><div className="pill-list">{review.missing_keywords?.length ? review.missing_keywords.map((item) => <Pill key={item}>{item}</Pill>) : <span className="muted-text">None. Your skills cover your top roles.</span>}</div></div>
            </div>}
          </>}
        </section>}

        {section === "assessment" && <section className="panel">
          <SectionTitle number="02" title={assessmentMode === "role" ? `${assessmentRole} Assessment` : "Skill Assessment"} text={assessmentMode === "role" ? "Answer all 10 questions selected for your chosen job role." : "Questions come from the skills in your resume. Refresh for a new set."} />

          {assessmentMode === "skill" ? <>
            {!analysis ? <div className="empty">Analyze your resume first to get your test.</div>
              : <div className="toolbar"><span>Skills: {resumeTestSkills.join(", ") || "none found"}</span><button className="secondary" onClick={loadResumeTest} disabled={assessmentBusy}>{assessmentBusy ? "Loading..." : "New questions"}</button></div>}
          </> : <div className="role-assessment-banner"><div><span className="eyebrow">SELECTED JOB ROLE</span><h3>{assessmentRole}</h3><p>Complete all {assessmentQuestions.length || 10} questions. Your score will be shown when you submit.</p></div><button className="secondary" onClick={() => setSection("career")}>Change job role</button></div>}

          {assessmentMessage && <p className="status-message">{assessmentMessage}</p>}
          {assessmentQuestions.length > 0 && <div className="cp-progress"><div className="meter"><i style={{ width: `${(Object.keys(assessmentAnswers).length / assessmentQuestions.length) * 100}%` }} /></div><span>{Object.keys(assessmentAnswers).length} of {assessmentQuestions.length} answered</span></div>}

          {assessmentQuestions.map((q, index) => <div className="question-card" key={q.id}>
            <div className="card-top"><b>Question {index + 1} of {assessmentQuestions.length}</b>{q.source_skill && <span className="pill">{q.source_skill}</span>}</div>
            <h3>{q.question}</h3>
            <div className="options">{q.options.map((option) => <label key={option}><input type="radio" name={`q-${q.id}`} checked={assessmentAnswers[String(q.id)] === option} onChange={() => setAssessmentAnswers((x) => ({ ...x, [String(q.id)]: option }))} />{option}</label>)}</div>
          </div>)}
          {assessmentQuestions.length > 0 && !assessmentResult && <button className="primary" onClick={submitAssessment} disabled={assessmentBusy}>{assessmentBusy ? "Evaluating..." : "Submit Assessment"}</button>}

          {assessmentResult && <div className="assessment-report" id="assessment-result">
            <div className="score-card">
              <span>{assessmentMode === "role" ? "Overall role readiness" : "Resume skills score"}</span>
              <strong>{assessmentResult.score}%</strong>
              <b className={levelClass(assessmentResult.level)}>{assessmentResult.level}</b>
              <p>{assessmentResult.correct_answers} / {assessmentResult.total_questions} correct answers</p>
            </div>

            {assessmentMode === "skill" && <>
              <div className="result-card"><h3>Score by skill</h3>{assessmentResult.skill_breakdown?.map((item) => <div className="assessment-skill-row" key={item.skill}><div><strong>{item.skill}</strong><span>{item.correct}/{item.total} correct</span></div><b>{item.score}%</b><div className="meter"><i style={{ width: `${item.score}%` }} /></div></div>)}</div>
              <div className="result-card"><h3>Answer review</h3>{assessmentResult.question_feedback?.map((item, i) => <div className="assessment-skill-row cp-review" key={item.question_id}><div><strong>{i + 1}. {item.question}</strong><span>{item.correct ? "Correct ✓" : `Your answer: ${item.your_answer} · Correct answer: ${item.correct_answer}`}</span></div></div>)}</div>
              <div className="cp-actions"><button className="secondary" onClick={loadResumeTest}>Take a new test</button></div>
            </>}

            {assessmentMode === "role" && <>
              <div className="result-card"><h3>Your strengths</h3><div className="pill-list">{assessmentResult.strengths?.length ? assessmentResult.strengths.map((skill) => <Pill key={skill}>{skill}</Pill>) : <span className="muted-text">No skill area reached the strong (80%+) range. Use the improvement plan to choose what to practise first.</span>}</div></div>
              <div className="result-card"><h3>Skill-by-skill assessment</h3>{assessmentResult.skill_breakdown?.map((item) => <div className="assessment-skill-row" key={item.skill}><div><strong>{item.skill}</strong><span>{item.correct}/{item.total} correct · {item.status}</span></div><b>{item.score}%</b><div className="meter"><i style={{ width: `${item.score}%` }} /></div></div>)}</div>
              <div className="result-card improvement-plan"><h3>What you should improve next</h3>{assessmentResult.improvement_plan?.length ? <ol>{assessmentResult.improvement_plan.map((item) => <li key={item.skill}><strong>{item.skill}</strong> <span className="priority-label">{item.priority} priority</span><p>{item.advice}</p></li>)}</ol> : <p>Excellent result. Keep practising advanced tasks and build portfolio projects.</p>}</div>
              {skillGap && skillGap.target_role === assessmentRole && <div className="result-card"><h3>Resume skill gaps for {assessmentRole}</h3><h4>Missing from your resume</h4><div className="pill-list">{skillGap.missing_skills?.length ? skillGap.missing_skills.map((skill) => <Pill key={skill}>{skill}</Pill>) : <span className="muted-text">No missing mapped skills detected.</span>}</div><h4>Improve based on your tests</h4><div className="pill-list">{skillGap.skills_to_improve?.length ? skillGap.skills_to_improve.map((skill) => <Pill key={skill}>{skill}</Pill>) : <span className="muted-text">No mapped skill scored below 60%.</span>}</div></div>}
              <div className="cp-actions">
                <button className="secondary" onClick={() => setSection("gap")}>Next: see skill gap</button>
                <button className="secondary" onClick={() => setSection("roadmap")}>Build learning roadmap</button>
              </div>
            </>}
          </div>}
        </section>}

        {section === "career" && <section className="panel">
          <SectionTitle number="03" title="Career Fit" text="How your resume and test results match each main domain." />
          {careerRecommendations.length ? <>
            <div className="result-card">{careerRecommendations.map((d) => <div className="assessment-skill-row" key={d.role}><div><strong>{d.role}</strong><span>{d.matched_skills?.join(", ") || "No matching skills yet"}</span></div><b>{d.match_percentage}%</b><div className="meter"><i style={{ width: `${d.match_percentage}%` }} /></div></div>)}</div>
            <div className="result-card"><h3>Which job role do you want?</h3>
              <p className="muted-text">Type a role and take its test to see what is missing and what to improve.</p>
              <div className="toolbar">
                <input list="role-options" value={roleInput} onChange={(e) => setRoleInput(e.target.value)} placeholder="Example: SOC Analyst" aria-label="Job role" />
                <datalist id="role-options">{jobRoles.map((r) => <option key={r.title} value={r.title} />)}</datalist>
                <button className="primary" disabled={!findRole(roleInput)} onClick={() => startRoleAssessment(findRole(roleInput).title)}>Take role test</button>
              </div>
              {roleInput && !findRole(roleInput) && <p className="muted-text">Pick a role from the suggestions.</p>}
            </div>
          </> : <div className="empty">Analyze a resume first to see your domain match.</div>}
        </section>}

        {section === "gap" && <section className="panel">
          <SectionTitle number="04" title="Missing Skills & Improvement" text="See what you have, what needs practice and what is missing for your target role." />
          {targetBar}
          {skillGap ? <>
            <div className="result-card"><small>Role match for {skillGap.target_role}</small><strong className="big-number">{skillGap.match_percentage}%</strong>
              <p className="muted-text">{skillGap.matched_skills?.length || 0} of {skillGap.total_required_skills} required skills matched. </p></div>
            <div className="cp-three">
              <div className="result-card"><h3>Matched skills</h3><div className="pill-list">{skillGap.matched_skills?.length ? skillGap.matched_skills.map((s) => <Pill key={s}>{s}</Pill>) : <span className="muted-text">None yet</span>}</div></div>
              <div className="result-card"><h3>Needs practice</h3><div className="pill-list">{skillGap.skills_to_improve?.length ? skillGap.skills_to_improve.map((s) => <Pill key={s}>{s}</Pill>) : <span className="muted-text">No test score below 60%</span>}</div></div>
              <div className="result-card"><h3>Missing required skills</h3><div className="pill-list">{skillGap.missing_skills?.length ? skillGap.missing_skills.map((s) => <Pill key={s}>{s}</Pill>) : <span className="muted-text">None</span>}</div></div>
            </div>
            <button className="primary" onClick={() => setSection("roadmap")}>Build my learning roadmap</button>
          </> : <div className="empty">{analysis ? "Your skill gap appears once you choose a role." : "Analyze a resume first."}</div>}
        </section>}

        {section === "roadmap" && <section className="panel">
          <SectionTitle number="05" title="Learning Roadmap" text="A phased plan built only from your skill gap." />
          {targetBar}
          {selectedRole && <button className="secondary" onClick={generateRoadmap} disabled={busy}>{busy ? "Generating..." : "Regenerate roadmap"}</button>}
          {roadmapMessage && <p className="status-message">{roadmapMessage}</p>}
          {roadmapPhases.map((phase, pIndex) => <div className="roadmap-item cp-phase" key={phase.phase}>
            <span>{String(pIndex + 1).padStart(2, "0")}</span>
            <div><h3>{phase.phase}: {phase.title}</h3>
              <ul className="cp-checklist">{phase.tasks.map((task, tIndex) => {
                const key = `${pIndex}-${tIndex}`;
                return <li key={key}><label><input type="checkbox" checked={!!roadmapChecked[key]} onChange={() => setRoadmapChecked((x) => ({ ...x, [key]: !x[key] }))} /> <span className={roadmapChecked[key] ? "done" : ""}>{task}</span></label></li>;
              })}</ul></div>
          </div>)}
          {roadmap.length > 0 && <><h3 className="cp-subheading">Skill details</h3>
            <div className="roadmap-list">{roadmap.map((item, index) => <div className="roadmap-item" key={`${item.skill}-${index}`}><span>{String(index + 1).padStart(2, "0")}</span><div><h3>{item.skill}</h3><b>{item.level} · {item.reason}</b><p>{item.topics?.join(" • ")}</p></div></div>)}</div></>}
        </section>}

        {section === "jobs" && <section className="panel job-browser"><SectionTitle number="06" title="Career Categories & Job Recommendations" text="Explore all 16 technology categories and 635 career roles. Resume-based matches appear first after analysis." />
          {!selectedJobRole && <>
            <div className="job-browser-toolbar"><input value={jobRoleSearch} onChange={(e) => setJobRoleSearch(e.target.value)} placeholder="Search roles or skills..." aria-label="Search career roles" /><select value={jobExperience} onChange={(e) => setJobExperience(e.target.value)}><option>Any experience</option><option>Fresher</option><option>0–2 years</option><option>3–5 years</option><option>5+ years</option></select><button className="secondary" onClick={loadJobs} disabled={jobsBusy}>{jobsBusy ? "Loading..." : "Match Roles to Resume"}</button></div>
            {!selectedJobCategory && !showingAllRoles && !jobRoleSearch.trim() && analysis && <div className="resume-recommended-roles"><div className="role-browser-heading"><div><h3>Recommended roles for your resume</h3><p>Ranked by overlap with your detected skills. Choose a role to view the match and take its assessment.</p></div><span className="pill">{analysis.skill_count || analysis.skills?.length || 0} skills detected</span></div><div className="job-role-grid">{visibleJobRoles.slice().sort((x, y) => (y.match_percentage || 0) - (x.match_percentage || 0)).slice(0, 6).map((role) => <article className="job-role-card recommended-role-card" key={`recommended-${role.category}-${role.title}`}><div className="card-top"><span className="eyebrow">{role.category}</span><strong>{role.match_percentage ?? 0}% match</strong></div><h3>{role.title}</h3><p>{role.description}</p><div className="pill-list">{(role.skills || []).slice(0, 5).map((skill) => <Pill key={skill}>{skill}</Pill>)}</div><button className="primary" onClick={() => viewCareerRole(role)}>Choose this job</button></article>)}</div><button className="secondary" onClick={showAllCareerRoles}>Explore all career roles</button></div>}
            {!selectedJobCategory && !showingAllRoles && !jobRoleSearch.trim() && <div className="job-category-grid">{jobCategories.map((category) => <button className="job-category-card" key={category.name} onClick={() => chooseJobCategory(category.name)}><span className="category-icon">{({"Software Development":"⌘","Cybersecurity":"⌁","Data Analytics & Business Intelligence":"▥","Cloud Computing":"☁","DevOps & Platform Engineering":"⚙","IT Infrastructure & Support":"▣","Networking":"⌘","Software Testing & QA":"✓","AI & Machine Learning":"✳","Database Management":"▤","Mobile Development":"▯","Embedded Systems & IoT":"◉","Enterprise Applications":"▦","Blockchain & Web3":"◇","Game Development":"◈","Product, Project & Agile":"↗"})[category.name] || "◌"}</span><strong>{category.name}</strong><span className="category-count">{category.role_count} roles</span><small>{category.description}</small></button>)}</div>}
            {(selectedJobCategory || showingAllRoles) && <div className="role-browser-heading"><div><button className="text-button" onClick={() => { setSelectedJobCategory(""); setSelectedJobRole(""); setShowingAllRoles(false); setJobRoles([]); setJobs([]); setJobRoleSearch(""); }}>← All categories</button><h3>{selectedJobCategory || "All technology career roles"}</h3><p>{jobRoles.length} roles {selectedJobCategory ? "in this category" : "across all categories"}</p></div><button className="secondary" onClick={showAllCareerRoles}>Browse all roles</button></div>}
            {(selectedJobCategory || jobRoleSearch.trim() || showingAllRoles) && <div className="job-role-grid">{visibleJobRoles.map((role) => <article className="job-role-card" key={`${role.category}-${role.title}`}><div className="card-top"><span className="eyebrow">{role.category}</span><strong>{role.match_percentage ?? 0}% match</strong></div><h3>{role.title}</h3><p>{role.description}</p><div className="pill-list">{(role.skills || []).map((skill) => <Pill key={skill}>{skill}</Pill>)}</div><button className="secondary" onClick={() => viewCareerRole(role)}>Explore role</button></article>)}</div>}
            {!selectedJobCategory && !jobRoleSearch.trim() && !showingAllRoles && <div className="job-browser-empty"><h3>Explore {jobCategories.reduce((n, c) => n + c.role_count, 0)} career roles</h3><p>Select a category above or search for a role or skill. Analyze a resume first to calculate personalized match percentages.</p><button className="primary" onClick={showAllCareerRoles}>Browse all career roles</button></div>}
          </>}
          {selectedJobRole && <div className="role-detail-panel"><button className="text-button" onClick={backToJobRoles}>← Back to roles</button>{jobs.length ? jobs.map((role) => <article className="role-match-detail" key={role.title}><div className="role-detail-top"><div><span className="eyebrow">{role.category}</span><h3>{role.title}</h3></div><div className="role-match-score"><strong>{role.match_percentage}%</strong><span>Resume skill match</span></div></div><p>{role.description}</p><div className="profile-grid"><div><small>Required skills</small><strong>{role.skills?.length || 0}</strong></div><div><small>Matched skills</small><strong>{role.matched_skills?.length || 0}</strong></div><div><small>Skills to learn</small><strong>{role.missing_skills?.length || 0}</strong></div><div><small>Experience filter</small><strong>{jobExperience}</strong></div></div><h4>Skills you have</h4><div className="pill-list">{role.matched_skills?.length ? role.matched_skills.map((skill) => <Pill key={skill}>{skill}</Pill>) : <span className="muted-text">No matching required skills detected yet.</span>}</div><h4>Skills to develop</h4><div className="pill-list">{role.missing_skills?.length ? role.missing_skills.map((skill) => <Pill key={skill}>{skill}</Pill>) : <span className="muted-text">All listed role skills were detected.</span>}</div><div className="sample-notice">Career role profile from the CareerPilot dataset. Live job vacancies and employer application links are not connected yet.</div><div className="role-assessment-cta"><div><h4>Ready to test your skills for this role?</h4><p>Take a 10-question assessment tailored to this job profile.</p></div><button className="primary" onClick={() => startRoleAssessment(role.title)}>Start 10-question assessment</button></div></article>) : <div className="empty">{jobsBusy ? "Loading role details..." : "No role details found."}</div>}</div>}
          {jobMessage && <p className="status-message">{jobMessage}</p>}
        </section>}

        {section === "matcher" && <section className="panel">
          <SectionTitle number="07" title="Job Matcher" text="Choose a role. The match uses your resume skills and test scores." />
          {!analysis ? <div className="empty">Analyze your resume first.</div> : <>
            <div className="toolbar">{roleSelect(selectedRole, (role) => { setRoleInput(role); chooseRole(role); })}</div>
            {roleMatch != null && <>
              <div className="job-match-summary"><div><strong>{roleMatch}%</strong><span>Job match</span></div><div><strong>{skillGap.matched_skills?.length || 0}</strong><span>Skills matched</span></div><div><strong>{skillGap.missing_skills?.length || 0}</strong><span>Skills missing</span></div></div>
              <div className="gap-grid">
                <div className="result-card"><h3>You have</h3><div className="pill-list">{skillGap.matched_skills?.map((x) => <Pill key={x}>{x}{testedMap.has(x.toLowerCase()) ? ` · ${testedMap.get(x.toLowerCase()).score}%` : ""}</Pill>)}</div></div>
                <div className="result-card"><h3>Missing or to improve</h3><div className="pill-list">{[...new Set([...(skillGap.missing_skills || []), ...(skillGap.skills_to_improve || [])])].map((x) => <Pill key={x}>{x}</Pill>)}</div></div>
              </div>
            </>}
          </>}
        </section>}

        {section === "interview" && <section className="panel">
          <SectionTitle number="08" title="Interview Preparation" text="Practice technical and behavioral questions for any role and evaluate your answers." />
          {targetBar}
          {selectedRole && <div className="toolbar">
            <select value={interviewType} onChange={(e) => { setInterviewType(e.target.value); loadInterview(selectedRole, e.target.value); }} aria-label="Question type"><option>All</option><option>Technical</option><option>Behavioral</option></select>
            <button className="primary" onClick={() => loadInterview()} disabled={interviewBusy}>{interviewBusy ? "Loading..." : "New questions"}</button>
          </div>}
          {interviewMessage && <p className="status-message">{interviewMessage}</p>}
          {interviewQuestions.map((q, index) => <div className="question-card" key={q.id}>
            <div className="card-top"><b>Question {index + 1}</b><span><span className="pill">{q.type}</span> <span className="pill">{q.difficulty}</span></span></div>
            <h3>{q.question}</h3>
            <textarea value={interviewAnswers[q.id] || ""} onChange={(e) => setInterviewAnswers((x) => ({ ...x, [q.id]: e.target.value }))} rows={5} placeholder="Write your answer..." />
            <div className="cp-actions">
              <button className="secondary" onClick={() => evaluateInterview(q.id)} disabled={!!evaluating[q.id]}>{evaluating[q.id] ? "Evaluating..." : "Evaluate Answer"}</button>
              <button className="text-button" onClick={() => toggleSample(q.id)}>{interviewSamples[q.id] ? "Hide sample answer" : "Show sample answer"}</button>
            </div>
            {interviewResults[q.id] && <div className="feedback"><strong>{interviewResults[q.id].score}% · <span className={levelClass(interviewResults[q.id].level)}>{interviewResults[q.id].level}</span></strong><p>{interviewResults[q.id].feedback}</p>
              {interviewResults[q.id].missing_points?.length > 0 && <p className="muted-text">Try to mention: {interviewResults[q.id].missing_points.join(", ")}</p>}</div>}
            {interviewSamples[q.id] && <div className="feedback cp-sample"><strong>Sample answer</strong><p>{interviewSamples[q.id].reference_answer}</p>
              <p className="muted-text">Key points: {interviewSamples[q.id].key_points?.join(", ")}</p></div>}
          </div>)}
        </section>}

        {section === "history" && <section className="panel">
          <SectionTitle number="09" title="Career History" text="Save your progress and reopen past analyses, test scores and job matches." />
          <div className="history-actions"><button className="primary" onClick={saveHistory} disabled={savingHistory}>{savingHistory ? "Saving..." : "Save Current Career Journey"}</button><button className="secondary" onClick={loadHistory} disabled={historyBusy}>{historyBusy ? "Loading..." : "Refresh History"}</button></div>
          {historyMessage && <p className="status-message">{historyMessage}</p>}
          {history.length ? history.map((item) => <div className="history-card cp-history" key={item.id}>
            <div className="cp-history-top">
              <div><span>{formatDate(item.created_at)} · {item.resume_name || "Resume"}</span><h3>{item.target_role || "Career role not selected"}</h3>
                <p>{item.skills?.length || 0} skills • {item.assessment_results?.length || 0} skill tests{item.average_assessment_score != null ? ` (avg ${item.average_assessment_score}%)` : ""}{item.top_career_fit ? ` • Top fit: ${item.top_career_fit.role} ${item.top_career_fit.match_percentage}%` : ""}</p></div>
              <div className="cp-actions"><button className="secondary" onClick={() => setOpenHistoryId(openHistoryId === item.id ? null : item.id)}>{openHistoryId === item.id ? "Hide details" : "View details"}</button><button className="danger" onClick={() => deleteHistory(item.id)}>Delete</button></div>
            </div>
            {openHistoryId === item.id && <div className="cp-history-details">
              <h4>Skills</h4><div className="pill-list">{item.skills?.map((s) => <Pill key={s}>{s}</Pill>)}</div>
              <h4>Skill test results</h4>{item.assessment_results?.length ? <div className="pill-list">{item.assessment_results.map((r) => <span key={r.skill} className="pill">{r.skill}: {r.score}% <span className={levelClass(r.level)}>{r.level}</span></span>)}</div> : <span className="muted-text">No tests saved.</span>}
              <h4>Top career fits</h4>{item.career_recommendations?.length ? <ul className="cp-list">{item.career_recommendations.slice(0, 5).map((r) => <li key={r.role}>{r.role} - {r.match_percentage}%</li>)}</ul> : <span className="muted-text">None saved.</span>}
              {item.job_recommendations?.length > 0 && <><h4>Saved job match</h4><ul className="cp-list">{item.job_recommendations.map((j, i) => <li key={i}>{j.title}: {j.match_percentage}% match{j.missing_skills?.length ? ` · missing ${j.missing_skills.join(", ")}` : ""}</li>)}</ul></>}
              {item.roadmap?.length > 0 && <><h4>Roadmap skills</h4><div className="pill-list">{item.roadmap.map((r) => <Pill key={r.skill}>{r.skill}</Pill>)}</div></>}
              {item.interview_results?.length > 0 && <><h4>Interview practice</h4><p className="muted-text">{item.interview_results.length} answers evaluated.</p></>}
            </div>}
          </div>) : <div className="empty">No saved career history yet.</div>}
        </section>}

        <div className="cp-actions cp-stepper">
          {step > 0 ? <button className="secondary" onClick={() => goTo(nav[step - 1][0])}>Back: {nav[step - 1][1]}</button> : <span />}
          {step < nav.length - 1 && <button className="primary" disabled={!analysis && section === "resume"} onClick={() => goTo(nav[step + 1][0])}>Next: {nav[step + 1][1]}</button>}
        </div>

        <footer>CareerPilot — AI-Powered Career Development Platform</footer>
      </main>
    </div>
  );
}

export default App;
