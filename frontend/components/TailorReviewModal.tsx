"use client";

import { useEffect, useState } from "react";
import { approveTailoringTask, createTailoringTask, fetchTailoringTask, regenerateTailoringTask, TailorPreviewResponse } from "@/lib/api";

interface Props {
  initialJobId?: string;
  initialJobTitle?: string;
  initialCompany?: string;
  initialJobDescription?: string;
  initialApplyUrl?: string;
  onClose: () => void;
  onApproved: () => void;
}

export default function TailorReviewModal({
  initialJobId,
  initialJobTitle = "",
  initialCompany = "",
  initialJobDescription = "",
  initialApplyUrl = "",
  onClose,
  onApproved,
}: Props) {
  const [step, setStep] = useState<"input" | "processing" | "review">("processing");
  const [progressText, setProgressText] = useState("Reading Job Description & Extracting Requirements...");
  const [jobTitle, setJobTitle] = useState(initialJobTitle);
  const [company, setCompany] = useState(initialCompany);
  const [jobDescription, setJobDescription] = useState(initialJobDescription);
  const [applyUrl, setApplyUrl] = useState(initialApplyUrl);

  const [previewData, setPreviewData] = useState<TailorPreviewResponse | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [editableCoverLetter, setEditableCoverLetter] = useState("");
  const [editableTailoredText, setEditableTailoredText] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (initialJobId || (initialJobTitle && initialJobDescription)) {
      runTailoring();
    } else {
      setStep("input");
    }
  }, []);

  async function runTailoring() {
    setStep("processing");
    setError("");
    try {
      const task = taskId ? await regenerateTailoringTask(taskId) : await createTailoringTask({
        job_id: initialJobId || undefined,
        job_title: jobTitle || undefined,
        company: company || undefined,
        job_description: jobDescription || undefined,
        apply_url: applyUrl || undefined,
        workflow: initialJobId ? "job" : "manual",
      });
      setTaskId(task.id);
      setProgressText(task.progress_step);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || "Failed to generate resume tailoring.";
      setError(msg);
      setStep("input");
    }
  }

  useEffect(() => {
    if (!taskId || step !== "processing") return;
    const interval = window.setInterval(async () => {
      try {
        const task = await fetchTailoringTask(taskId);
        setProgressText(task.progress_step);
        if (task.status === "failed") { setError(task.error || "Failed to generate resume tailoring."); setStep("input"); return; }
        if (task.status === "complete") {
          const data: TailorPreviewResponse = { job_id: task.job_id, job_title: task.job_title, company: task.company, job_description: task.job_description, apply_url: task.apply_url, original_resume_text: task.original_resume_text, tailored_resume_text: task.tailored_resume_text || "", summary: task.summary || "", skills_order: task.skills_order || "", ats_score: task.ats_score || 0, keyword_score: task.keyword_score || 0, cover_letter_text: task.cover_letter_text || "", ai_version: task.ai_version || "" };
          setPreviewData(data); setJobTitle(data.job_title); setCompany(data.company); setJobDescription(data.job_description); setEditableTailoredText(data.tailored_resume_text); setEditableCoverLetter(data.cover_letter_text); setStep("review");
        }
      } catch { setError("Could not retrieve tailoring progress."); setStep("input"); }
    }, 800);
    return () => window.clearInterval(interval);
  }, [taskId, step]);

  async function handleApprove() {
    if (!previewData) return;
    setSubmitting(true);
    setError("");
    try {
      if (!taskId) return;
      await approveTailoringTask(taskId, { tailored_resume_text: editableTailoredText, cover_letter_text: editableCoverLetter });
      onApproved();
    } catch (err: any) {
      const msg = err?.response?.data?.detail || "Failed to save application.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-6xl flex-col rounded-lg border border-slate-800 bg-slate-900 shadow-2xl">
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-slate-800 p-4">
          <div>
            <h2 className="text-lg font-bold text-slate-100">
              {step === "input" ? "Tailor Resume for Custom Job" : `AI Application Workflow — ${company || "Target Job"}`}
            </h2>
            <p className="text-xs text-slate-400">
              Human-in-the-loop review: Review tailored resume & cover letter before approving and saving.
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            ✕
          </button>
        </div>

        {/* Modal Body */}
        <div className="flex-1 overflow-y-auto p-4">
          {error && <div className="mb-4 rounded bg-red-950/80 p-3 text-xs text-red-300 border border-red-800">{error}</div>}

          {/* INPUT FORM (if not launched from an existing job) */}
          {step === "input" && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Job Title</label>
                  <input
                    className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                    value={jobTitle}
                    onChange={(e) => setJobTitle(e.target.value)}
                    placeholder="e.g. Senior DevOps Engineer"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Company Name</label>
                  <input
                    className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="e.g. Stripe"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Application URL (optional)</label>
                <input
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  value={applyUrl}
                  onChange={(e) => setApplyUrl(e.target.value)}
                  placeholder="https://careers.stripe.com/jobs/..."
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Job Description (paste full text)</label>
                <textarea
                  className="h-48 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste the requirements, responsibilities, and job description here..."
                />
              </div>
              <div className="flex justify-end gap-3">
                <button onClick={onClose} className="rounded px-4 py-2 text-xs font-medium text-slate-400 hover:text-white">
                  Cancel
                </button>
                <button
                  disabled={!jobDescription.trim()}
                  onClick={runTailoring}
                  className="rounded bg-emerald-600 px-5 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  Generate Tailored Resume & Cover Letter
                </button>
              </div>
            </div>
          )}

          {/* PROCESSING STATE */}
          {step === "processing" && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="mb-4 h-10 w-10 animate-spin rounded-full border-4 border-slate-700 border-t-emerald-500" />
              <p className="text-sm font-semibold text-emerald-400">{progressText}</p>
              <p className="mt-2 text-xs text-slate-500">
                Rewriting experience bullets, matching ATS keywords, and drafting custom cover letter...
              </p>
            </div>
          )}

          {/* REVIEW STATE */}
          {step === "review" && previewData && (
            <div className="space-y-6">
              {/* ATS Badges Header */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded bg-slate-950 p-3 border border-slate-800">
                <div className="flex items-center gap-4">
                  <div>
                    <span className="text-xs text-slate-400">ATS Match Score:</span>
                    <span className="ml-2 font-mono text-sm font-bold text-emerald-400">
                      {Math.round((previewData.ats_score || 0) * 100)}%
                    </span>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Keyword Density:</span>
                    <span className="ml-2 font-mono text-sm font-bold text-sky-400">
                      {Math.round((previewData.keyword_score || 0) * 100)}%
                    </span>
                  </div>
                </div>
                <div className="text-xs text-slate-500">AI Engine: <span className="text-slate-300 font-mono">{previewData.ai_version}</span></div>
              </div>

              {/* Side-by-side comparison */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                {/* Left: Original Base Resume */}
                <div className="flex flex-col rounded border border-slate-800 bg-slate-950 p-3">
                  <div className="mb-2 flex items-center justify-between border-b border-slate-800 pb-2">
                    <span className="text-xs font-semibold text-slate-400">ORIGINAL BASE RESUME</span>
                    <span className="text-[10px] text-slate-500">Unchanged Source of Truth</span>
                  </div>
                  <div className="h-72 overflow-y-auto whitespace-pre-wrap font-mono text-xs text-slate-400 p-2 bg-slate-900/50 rounded">
                    {previewData.original_resume_text || "No base resume set."}
                  </div>
                </div>

                {/* Right: Tailored Resume */}
                <div className="flex flex-col rounded border border-emerald-900/50 bg-slate-950 p-3">
                  <div className="mb-2 flex items-center justify-between border-b border-slate-800 pb-2">
                    <span className="text-xs font-semibold text-emerald-400">TAILORED RESUME VARIANT</span>
                    <span className="text-[10px] text-emerald-500">Editable preview</span>
                  </div>
                  <textarea
                    className="h-72 w-full resize-none rounded bg-slate-900/50 p-2 font-mono text-xs text-slate-200 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    value={editableTailoredText}
                    onChange={(e) => setEditableTailoredText(e.target.value)}
                  />
                </div>
              </div>

              {/* Bottom: Generated Cover Letter */}
              <div className="rounded border border-slate-800 bg-slate-950 p-3">
                <div className="mb-2 flex items-center justify-between border-b border-slate-800 pb-2">
                  <span className="text-xs font-semibold text-sky-400">GENERATED COVER LETTER</span>
                  <span className="text-[10px] text-slate-500">Editable before saving</span>
                </div>
                <textarea
                  className="h-44 w-full resize-none rounded bg-slate-900/50 p-2 font-sans text-xs leading-relaxed text-slate-200 focus:outline-none focus:ring-1 focus:ring-sky-500"
                  value={editableCoverLetter}
                  onChange={(e) => setEditableCoverLetter(e.target.value)}
                  placeholder="Cover letter draft..."
                />
              </div>

              {/* Action Buttons */}
              <div className="flex items-center justify-between pt-2">
                <button
                  onClick={runTailoring}
                  className="rounded border border-slate-700 bg-slate-800 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-700 hover:text-white"
                >
                  🔄 Regenerate
                </button>

                <div className="flex items-center gap-3">
                  <button onClick={onClose} className="rounded px-4 py-2 text-xs font-medium text-slate-400 hover:text-white">
                    Cancel
                  </button>
                  <button
                    disabled={submitting}
                    onClick={handleApprove}
                    className="rounded bg-emerald-600 px-6 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                  >
                    {submitting ? "Saving & Generating PDFs..." : initialJobId ? "Approve & Track Application" : "Approve & Save Documents"}
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
