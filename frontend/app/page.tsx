"use client";

import { useEffect, useState } from "react";
import {
  login,
  registerUser,
  fetchJobs,
  discoverJobs,
  scoreJob,
  fetchResumes,
  fetchApplications,
  fetchDashboardStats,
  fetchProfile,
  Job,
  Resume,
  ApplicationRecord,
  DashboardStats,
  getTailoredResumePdfUrl,
  getCoverLetterPdfUrl,
} from "@/lib/api";
import ProfilePanel from "@/components/ProfilePanel";
import TailorReviewModal from "@/components/TailorReviewModal";
import ApplicationDetailModal from "@/components/ApplicationDetailModal";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";

export default function Dashboard() {
  const [authed, setAuthed] = useState(false);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [showProfile, setShowProfile] = useState(false);

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [busyJobId, setBusyJobId] = useState<string | null>(null);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchLocation, setSearchLocation] = useState("");
  const [workMode, setWorkMode] = useState("all");
  const [postedWithin, setPostedWithin] = useState("all");
  const [minScore, setMinScore] = useState(0);
  const [isDiscovering, setIsDiscovering] = useState(false);

  // Modals state
  const [tailorModalJob, setTailorModalJob] = useState<Job | null>(null);
  const [showCustomJdModal, setShowCustomJdModal] = useState(false);
  const [selectedAppId, setSelectedAppId] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && window.localStorage.getItem("access_token")) {
      setAuthed(true);
    }
  }, []);

  useEffect(() => {
    if (authed) {
      refreshAll();
      checkProfileComplete();
    }
  }, [authed]);

  async function refreshAll() {
    try {
      const [s, j, r, a] = await Promise.all([
        fetchDashboardStats(),
        fetchJobs({
          work_mode: workMode !== "all" ? workMode : undefined,
          query: searchQuery || undefined,
          location: searchLocation || undefined,
          posted_within: postedWithin !== "all" ? postedWithin : undefined,
        }),
        fetchResumes(),
        fetchApplications(),
      ]);
      setStats(s);
      setJobs(j);
      setResumes(r);
      setApplications(a);
    } catch (err) {
      console.error("Failed to load dashboard data", err);
    }
  }

  useEffect(() => {
    if (authed) {
      fetchJobs({
        work_mode: workMode !== "all" ? workMode : undefined,
        query: searchQuery || undefined,
        location: searchLocation || undefined,
        posted_within: postedWithin !== "all" ? postedWithin : undefined,
      }).then(setJobs).catch(console.error);
    }
  }, [workMode, searchQuery, searchLocation, postedWithin]);

  async function checkProfileComplete() {
    try {
      const profile = await fetchProfile();
      if (!profile.base_resume_text) {
        setShowProfile(true);
      }
    } catch {
      // ignore
    }
  }

  async function handleLogin() {
    setAuthError("");
    try {
      await login(email, password);
      setAuthed(true);
    } catch {
      setAuthError("Login failed. Check your email and password.");
    }
  }

  async function handleRegister() {
    setAuthError("");
    try {
      await registerUser(email, password, fullName);
      await login(email, password);
      setAuthed(true);
    } catch {
      setAuthError("Registration failed. That email may already be in use.");
    }
  }

  async function handleDiscover() {
    setIsDiscovering(true);
    try {
      await discoverJobs();
      await refreshAll();
    } finally {
      setIsDiscovering(false);
    }
  }

  async function handleScore(jobId: string) {
    setBusyJobId(jobId);
    try {
      const updated = await scoreJob(jobId);
      setJobs((prev) => prev.map((j) => (j.id === jobId ? updated : j)));
    } finally {
      setBusyJobId(null);
    }
  }

  if (!authed) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-950 p-4">
        <div className="w-full max-w-sm space-y-4 rounded-lg border border-slate-800 bg-slate-900 p-6 shadow-xl">
          <h1 className="text-xl font-bold text-slate-100">{mode === "login" ? "Sign in to Assistant" : "Create Account"}</h1>
          {mode === "register" && (
            <input
              className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              placeholder="Full name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          )}
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            placeholder="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {authError && <p className="text-sm text-red-400">{authError}</p>}
          <button
            className="w-full rounded bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-500"
            onClick={mode === "login" ? handleLogin : handleRegister}
          >
            {mode === "login" ? "Log in" : "Register"}
          </button>
          <button
            className="w-full text-xs text-slate-400 hover:text-slate-200"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setAuthError("");
            }}
          >
            {mode === "login" ? "No account yet? Register" : "Already have an account? Log in"}
          </button>
        </div>
      </main>
    );
  }

  const chartData = stats
    ? Object.entries(stats.applications_by_day).map(([date, count]) => ({ date, count }))
    : [];

  const visibleJobs = jobs.filter((j) => (j.match_score ?? 0) >= minScore);

  return (
    <main className="mx-auto max-w-6xl space-y-8 p-6 text-slate-100">
      {/* Header */}
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-white">AI Job Application Platform</h1>
          <p className="text-xs text-slate-400">Automated job discovery, AI resume tailoring, PDF generation & application tracking</p>
        </div>
        <div className="flex gap-2">
          <button
            className="rounded border border-slate-700 bg-slate-800 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
            onClick={() => setShowProfile((v) => !v)}
          >
            {showProfile ? "Hide Resume & Profile" : "Edit Base Resume & Profile"}
          </button>
          <button
            disabled={isDiscovering}
            className="rounded bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
            onClick={handleDiscover}
          >
            {isDiscovering ? "Discovering..." : "⚡ Run Job Discovery"}
          </button>
        </div>
      </header>

      {/* Profile Section */}
      {showProfile && <ProfilePanel onSaved={refreshAll} />}

      {/* FEATURE 7: Homepage Hero Cards */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {/* Card 1: Find Jobs & Auto Apply */}
        <div className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-900 p-5 shadow-lg">
          <div>
            <div className="mb-2 flex items-center gap-2 text-emerald-400">
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
              <h2 className="text-base font-bold text-slate-100">Find Jobs & Auto Apply</h2>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Search recent jobs across Greenhouse, Lever, Ashby, SmartRecruiters, Workday, Google Jobs, and LinkedIn.
              Run free ATS scoring and tailor resumes in one click.
            </p>
          </div>
          <button
            onClick={() => {
              const jobsEl = document.getElementById("jobs-section");
              jobsEl?.scrollIntoView({ behavior: "smooth" });
            }}
            className="mt-4 w-full rounded bg-slate-800 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700 hover:text-white"
          >
            Browse & Discover Jobs ↓
          </button>
        </div>

        {/* Card 2: Paste Job Description */}
        <div className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-900 p-5 shadow-lg">
          <div>
            <div className="mb-2 flex items-center gap-2 text-sky-400">
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h2 className="text-base font-bold text-slate-100">Paste Job Description / URL</h2>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              No job board required! Paste any JD or URL from LinkedIn, Naukri, or company sites. Generate a tailored resume + cover letter, preview side-by-side, approve, and download PDFs.
            </p>
          </div>
          <button
            onClick={() => setShowCustomJdModal(true)}
            className="mt-4 w-full rounded bg-sky-600 py-2 text-xs font-semibold text-white transition hover:bg-sky-500"
          >
            Paste JD & Tailor Now ⚡
          </button>
        </div>
      </section>

      {/* Analytics Stats */}
      {stats && (
        <section className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-8">
          {[
            ["Jobs found", stats.total_jobs_found],
            ["Applied", stats.total_applied],
            ["Pending", stats.pending],
            ["Interview", stats.interview],
            ["Offer", stats.offer],
            ["Rejected", stats.rejected],
            ["Failed", stats.failed],
            ["Duplicate", stats.duplicate],
          ].map(([label, value]) => (
            <div key={label as string} className="rounded border border-slate-800 bg-slate-900 p-3 text-center">
              <p className="text-[11px] text-slate-400">{label}</p>
              <p className="text-lg font-bold text-slate-100">{value}</p>
            </div>
          ))}
        </section>
      )}

      {/* Applications Chart */}
      {chartData.length > 0 && (
        <section className="rounded border border-slate-800 bg-slate-900 p-4">
          <h2 className="mb-3 text-xs font-semibold text-slate-300">Applications Activity</h2>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
              <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b" }} />
              <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </section>
      )}

      {/* FEATURE 5: Advanced Job Discovery & Filters */}
      <section id="jobs-section" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-slate-100">Job Board & Discovery</h2>
          <span className="text-xs text-slate-400">{visibleJobs.length} jobs available</span>
        </div>

        {/* Filters Toolbar */}
        <div className="grid grid-cols-1 gap-3 rounded border border-slate-800 bg-slate-900 p-3 md:grid-cols-5">
          <input
            className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500"
            placeholder="Search keywords (e.g. Engineer, Python)..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <input
            className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500"
            placeholder="Location (e.g. Remote, Delhi)..."
            value={searchLocation}
            onChange={(e) => setSearchLocation(e.target.value)}
          />
          <select
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-300"
            value={workMode}
            onChange={(e) => setWorkMode(e.target.value)}
          >
            <option value="all">All Work Modes</option>
            <option value="remote">Remote Only</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">On-site</option>
          </select>
          <select
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-300"
            value={postedWithin}
            onChange={(e) => setPostedWithin(e.target.value)}
          >
            <option value="all">All Dates Posted</option>
            <option value="24h">Past 24 Hours</option>
            <option value="3d">Past 3 Days</option>
            <option value="7d">Past Week</option>
            <option value="30d">Past Month</option>
          </select>
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-slate-400">Min ATS %</span>
            <input
              type="number"
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-200"
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
            />
          </div>
        </div>

        {/* Job Cards List */}
        <div className="space-y-3">
          {visibleJobs.map((job) => (
            <div key={job.id} className="rounded border border-slate-800 bg-slate-900 p-4 transition hover:border-slate-700">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold text-slate-100">
                    {job.title} <span className="text-slate-400 font-normal">· {job.company}</span>
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-400">
                    {job.location || "Location N/A"} {job.remote ? "· Remote" : ""} · Source: <span className="capitalize">{job.source}</span>
                  </p>
                </div>
                <div className="text-right text-xs">
                  {job.match_score !== null && (
                    <p className="font-mono text-emerald-400">ATS Match: {Math.round(job.match_score * 100)}%</p>
                  )}
                  {job.posted_at && (
                    <p className="text-[10px] text-slate-500">Posted {new Date(job.posted_at).toLocaleDateString()}</p>
                  )}
                </div>
              </div>

              {job.missing_skills && (
                <p className="mt-2 text-xs text-amber-400">Skill Gaps: {job.missing_skills}</p>
              )}

              <div className="mt-3 flex items-center gap-2">
                <button
                  disabled={busyJobId === job.id}
                  className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-700 disabled:opacity-50"
                  onClick={() => handleScore(job.id)}
                >
                  Score Match
                </button>
                <button
                  className="rounded bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-500"
                  onClick={() => setTailorModalJob(job)}
                >
                  Tailor Resume & Preview ⚡
                </button>
                {job.apply_url && (
                  <a
                    href={job.apply_url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded bg-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-700"
                  >
                    Open Apply URL ↗
                  </a>
                )}
              </div>
            </div>
          ))}

          {visibleJobs.length === 0 && (
            <div className="rounded border border-dashed border-slate-800 bg-slate-950 p-8 text-center text-xs text-slate-500">
              No jobs matching criteria. Click "Run Job Discovery" or adjust filters above.
            </div>
          )}
        </div>
      </section>

      {/* FEATURE 4: Application Tracker Section */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-slate-100">Application Tracker</h2>
        <div className="space-y-2">
          {applications.map((app) => {
            const job = jobs.find((j) => j.id === app.job_id);
            return (
              <div
                key={app.id}
                onClick={() => setSelectedAppId(app.id)}
                className="flex cursor-pointer items-center justify-between rounded border border-slate-800 bg-slate-900 p-3 transition hover:border-slate-700"
              >
                <div>
                  <p className="text-sm font-semibold text-slate-100">{job ? `${job.title} · ${job.company}` : "Tracked Job Application"}</p>
                  <p className="text-xs text-slate-500">
                    Updated {new Date(app.status_updated_at).toLocaleString()} • Click to view generated resume & cover letter PDFs
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`rounded px-2.5 py-1 text-xs font-medium capitalize ${
                    app.status === "applied" ? "bg-emerald-950 text-emerald-400 border border-emerald-800" :
                    app.status === "interview" ? "bg-sky-950 text-sky-400 border border-sky-800" :
                    app.status === "offer" ? "bg-purple-950 text-purple-400 border border-purple-800" :
                    "bg-slate-800 text-slate-300"
                  }`}>
                    {app.status}
                  </span>
                  <span className="text-xs text-slate-400">View details →</span>
                </div>
              </div>
            );
          })}

          {applications.length === 0 && (
            <div className="rounded border border-dashed border-slate-800 bg-slate-950 p-6 text-center text-xs text-slate-500">
              No applications tracked yet. Tailor a resume for any job to begin tracking!
            </div>
          )}
        </div>
      </section>

      {/* Resume Library Section */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-slate-100">Tailored Resume Library</h2>
        <div className="space-y-2">
          {resumes.map((r) => (
            <details key={r.id} className="rounded border border-slate-800 bg-slate-900 p-3">
              <summary className="cursor-pointer text-xs font-semibold text-slate-200 flex items-center justify-between">
                <span>{r.label} — ATS {r.ats_score ? `${Math.round(r.ats_score * 100)}%` : "N/A"}</span>
                {r.pdf_path && (
                  <a
                    href={getTailoredResumePdfUrl(r.id)}
                    download
                    onClick={(e) => e.stopPropagation()}
                    className="ml-2 rounded bg-slate-800 px-2 py-0.5 text-[10px] text-emerald-400 hover:bg-slate-700"
                  >
                    Download PDF
                  </a>
                )}
              </summary>
              <p className="mt-2 text-xs text-slate-400">{r.summary}</p>
              <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] text-slate-300">{r.tailored_text}</pre>
            </details>
          ))}

          {resumes.length === 0 && (
            <p className="text-xs text-slate-500">No tailored resumes created yet.</p>
          )}
        </div>
      </section>

      {/* MODALS */}
      {tailorModalJob && (
        <TailorReviewModal
          initialJobId={tailorModalJob.id}
          initialJobTitle={tailorModalJob.title}
          initialCompany={tailorModalJob.company}
          initialJobDescription={tailorModalJob.description || ""}
          initialApplyUrl={tailorModalJob.apply_url}
          onClose={() => setTailorModalJob(null)}
          onApproved={() => {
            setTailorModalJob(null);
            refreshAll();
          }}
        />
      )}

      {showCustomJdModal && (
        <TailorReviewModal
          onClose={() => setShowCustomJdModal(false)}
          onApproved={() => {
            setShowCustomJdModal(false);
            refreshAll();
          }}
        />
      )}

      {selectedAppId && (
        <ApplicationDetailModal
          applicationId={selectedAppId}
          onClose={() => setSelectedAppId(null)}
          onUpdated={() => {
            refreshAll();
          }}
        />
      )}
    </main>
  );
}
