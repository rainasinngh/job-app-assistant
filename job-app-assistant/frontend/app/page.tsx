"use client";

import { useEffect, useState } from "react";
import {
  login,
  fetchJobs,
  discoverJobs,
  scoreJob,
  tailorResume,
  fetchResumes,
  fetchApplications,
  createApplication,
  updateApplicationStatus,
  fetchDashboardStats,
  Job,
  Resume,
  ApplicationRecord,
  DashboardStats,
} from "@/lib/api";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";

const STATUS_OPTIONS = ["pending", "applied", "interview", "offer", "rejected", "withdrawn", "duplicate", "failed"];

export default function Dashboard() {
  const [authed, setAuthed] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [busyJobId, setBusyJobId] = useState<string | null>(null);
  const [minScore, setMinScore] = useState(0);

  useEffect(() => {
    if (typeof window !== "undefined" && window.localStorage.getItem("access_token")) {
      setAuthed(true);
    }
  }, []);

  useEffect(() => {
    if (authed) refreshAll();
  }, [authed]);

  async function refreshAll() {
    const [s, j, r, a] = await Promise.all([
      fetchDashboardStats(),
      fetchJobs(),
      fetchResumes(),
      fetchApplications(),
    ]);
    setStats(s);
    setJobs(j);
    setResumes(r);
    setApplications(a);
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

  async function handleDiscover() {
    await discoverJobs();
    await refreshAll();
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

  async function handleTailor(jobId: string) {
    setBusyJobId(jobId);
    try {
      const resume = await tailorResume(jobId);
      setResumes((prev) => [resume, ...prev]);
      await createApplication(jobId, resume.id);
      await refreshAll();
    } finally {
      setBusyJobId(null);
    }
  }

  async function handleStatusChange(applicationId: string, status: string) {
    const updated = await updateApplicationStatus(applicationId, status);
    setApplications((prev) => prev.map((a) => (a.id === applicationId ? updated : a)));
    const s = await fetchDashboardStats();
    setStats(s);
  }

  if (!authed) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <div className="w-full max-w-sm space-y-4 rounded-lg border border-slate-800 bg-slate-900 p-6">
          <h1 className="text-xl font-semibold">Sign in</h1>
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            placeholder="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {authError && <p className="text-sm text-red-400">{authError}</p>}
          <button
            className="w-full rounded bg-emerald-600 px-3 py-2 font-medium hover:bg-emerald-500"
            onClick={handleLogin}
          >
            Log in
          </button>
          <p className="text-xs text-slate-500">
            No account yet? Register via POST /api/auth/register.
          </p>
        </div>
      </main>
    );
  }

  const chartData = stats
    ? Object.entries(stats.applications_by_day).map(([date, count]) => ({ date, count }))
    : [];

  const visibleJobs = jobs.filter((j) => (j.match_score ?? 0) >= minScore);

  return (
    <main className="mx-auto max-w-6xl space-y-8 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Job Application Assistant</h1>
        <button
          className="rounded bg-emerald-600 px-4 py-2 text-sm font-medium hover:bg-emerald-500"
          onClick={handleDiscover}
        >
          Run job discovery
        </button>
      </header>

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
            <div key={label as string} className="rounded border border-slate-800 bg-slate-900 p-3">
              <p className="text-xs text-slate-400">{label}</p>
              <p className="text-xl font-semibold">{value}</p>
            </div>
          ))}
        </section>
      )}

      {chartData.length > 0 && (
        <section className="rounded border border-slate-800 bg-slate-900 p-4">
          <h2 className="mb-3 text-sm font-medium text-slate-300">Applications per day</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
              <YAxis stroke="#64748b" fontSize={12} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b" }} />
              <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </section>
      )}

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Jobs</h2>
          <label className="flex items-center gap-2 text-sm text-slate-400">
            Min match score
            <input
              type="number"
              className="w-16 rounded border border-slate-700 bg-slate-950 px-2 py-1"
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
            />
          </label>
        </div>
        <div className="space-y-2">
          {visibleJobs.map((job) => (
            <div key={job.id} className="rounded border border-slate-800 bg-slate-900 p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-medium">
                    {job.title} <span className="text-slate-400">· {job.company}</span>
                  </p>
                  <p className="text-xs text-slate-500">
                    {job.location} {job.remote ? "· Remote" : ""} · {job.source}
                  </p>
                </div>
                <div className="text-right text-xs text-slate-400">
                  {job.match_score !== null && <p>Match: {job.match_score}</p>}
                  {job.ats_score !== null && <p>ATS: {job.ats_score}</p>}
                </div>
              </div>
              {job.missing_skills && (
                <p className="mt-2 text-xs text-amber-400">Missing: {job.missing_skills}</p>
              )}
              <div className="mt-3 flex gap-2">
                <button
                  disabled={busyJobId === job.id}
                  className="rounded bg-slate-700 px-3 py-1.5 text-xs hover:bg-slate-600 disabled:opacity-50"
                  onClick={() => handleScore(job.id)}
                >
                  Score
                </button>
                <button
                  disabled={busyJobId === job.id}
                  className="rounded bg-emerald-700 px-3 py-1.5 text-xs hover:bg-emerald-600 disabled:opacity-50"
                  onClick={() => handleTailor(job.id)}
                >
                  Tailor resume + track
                </button>
                <a
                  href={job.apply_url}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded bg-slate-800 px-3 py-1.5 text-xs hover:bg-slate-700"
                >
                  Open apply page
                </a>
              </div>
            </div>
          ))}
          {visibleJobs.length === 0 && (
            <p className="text-sm text-slate-500">
              No jobs yet. Configure GREENHOUSE_BOARD_TOKENS / LEVER_COMPANY_SLUGS / ASHBY_JOB_BOARD_NAMES
              in the backend .env, then click "Run job discovery".
            </p>
          )}
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-lg font-semibold">Applications</h2>
        <div className="space-y-2">
          {applications.map((a) => {
            const job = jobs.find((j) => j.id === a.job_id);
            return (
              <div key={a.id} className="flex items-center justify-between rounded border border-slate-800 bg-slate-900 p-3">
                <div>
                  <p className="text-sm font-medium">{job ? `${job.title} · ${job.company}` : a.job_id}</p>
                  <p className="text-xs text-slate-500">Updated {new Date(a.status_updated_at).toLocaleString()}</p>
                </div>
                <select
                  className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs"
                  value={a.status}
                  onChange={(e) => handleStatusChange(a.id, e.target.value)}
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
            );
          })}
          {applications.length === 0 && <p className="text-sm text-slate-500">No applications tracked yet.</p>}
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-lg font-semibold">Resume library</h2>
        <div className="space-y-2">
          {resumes.map((r) => (
            <details key={r.id} className="rounded border border-slate-800 bg-slate-900 p-3">
              <summary className="cursor-pointer text-sm font-medium">
                {r.label} — ATS {r.ats_score ?? "—"} / Keyword {r.keyword_score ?? "—"}
              </summary>
              <p className="mt-2 text-xs text-slate-400">{r.summary}</p>
              <pre className="mt-2 whitespace-pre-wrap text-xs text-slate-300">{r.tailored_text}</pre>
            </details>
          ))}
          {resumes.length === 0 && <p className="text-sm text-slate-500">No tailored resumes yet.</p>}
        </div>
      </section>
    </main>
  );
}
