"use client";

import { useEffect, useState } from "react";
import {
  ApplicationDetail,
  fetchApplicationDetails,
  getBaseResumePdfUrl,
  getCoverLetterPdfUrl,
  getTailoredResumePdfUrl,
  updateApplicationStatus,
} from "@/lib/api";

interface Props {
  applicationId: string;
  onClose: () => void;
  onUpdated: () => void;
}

export default function ApplicationDetailModal({ applicationId, onClose, onUpdated }: Props) {
  const [detail, setDetail] = useState<ApplicationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"tailored" | "cover_letter" | "original" | "jd">("tailored");
  const [currentStatus, setCurrentStatus] = useState("pending");
  const [notes, setNotes] = useState("");
  const [savingStatus, setSavingStatus] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    load();
  }, [applicationId]);

  async function load() {
    setLoading(true);
    try {
      const data = await fetchApplicationDetails(applicationId);
      setDetail(data);
      setCurrentStatus(data.status);
      setNotes(data.notes || "");
    } catch {
      setError("Failed to load application details.");
    } finally {
      setLoading(false);
    }
  }

  async function handleStatusChange(newStatus: string) {
    setCurrentStatus(newStatus);
    setSavingStatus(true);
    try {
      await updateApplicationStatus(applicationId, newStatus);
      onUpdated();
    } catch {
      setError("Failed to update status.");
    } finally {
      setSavingStatus(false);
    }
  }

  if (loading) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm">
        <p className="text-sm text-slate-400">Loading application details...</p>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm">
        <div className="rounded bg-slate-900 p-6 text-center">
          <p className="text-sm text-red-400">{error || "Application not found."}</p>
          <button onClick={onClose} className="mt-4 rounded bg-slate-800 px-4 py-2 text-xs text-white">
            Close
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col rounded-lg border border-slate-800 bg-slate-900 shadow-2xl">
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-slate-800 p-4">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-lg font-bold text-slate-100">{detail.title}</h2>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-medium text-slate-300">
                {detail.company}
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Tracked Application • Created {new Date(detail.created_at).toLocaleDateString()} • AI Model: {detail.ai_version}
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            ✕
          </button>
        </div>

        {/* Status & Actions Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center gap-3">
            <span className="text-xs font-medium text-slate-400">Application Status:</span>
            <select
              value={currentStatus}
              disabled={savingStatus}
              onChange={(e) => handleStatusChange(e.target.value)}
              className="rounded border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-emerald-400 focus:outline-none focus:ring-1 focus:ring-emerald-500"
            >
              <option value="pending">Pending Application</option>
              <option value="applied">Applied</option>
              <option value="interview">Interview Scheduled</option>
              <option value="offer">Job Offer</option>
              <option value="rejected">Rejected</option>
              <option value="withdrawn">Withdrawn</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            {detail.apply_url && (
              <a
                href={detail.apply_url}
                target="_blank"
                rel="noreferrer"
                className="rounded bg-sky-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-sky-600"
              >
                Apply Link ↗
              </a>
            )}
            {detail.tailored_resume_has_pdf && (
              <a
                href={getTailoredResumePdfUrl(detail.tailored_resume_id!)}
                download
                target="_blank"
                rel="noreferrer"
                className="rounded bg-emerald-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-600"
              >
                📄 Download Resume (PDF)
              </a>
            )}
            {detail.cover_letter_has_pdf && (
              <a
                href={getCoverLetterPdfUrl(detail.id)}
                download
                target="_blank"
                rel="noreferrer"
                className="rounded bg-indigo-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-600"
              >
                ✉️ Download Cover Letter (PDF)
              </a>
            )}
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-800 bg-slate-950/40 px-4">
          <button
            onClick={() => setActiveTab("tailored")}
            className={`border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === "tailored"
                ? "border-emerald-500 text-emerald-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            Tailored Resume
          </button>
          <button
            onClick={() => setActiveTab("cover_letter")}
            className={`border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === "cover_letter"
                ? "border-indigo-500 text-indigo-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            Cover Letter
          </button>
          <button
            onClick={() => setActiveTab("original")}
            className={`border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === "original"
                ? "border-sky-500 text-sky-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            Original Base Resume
          </button>
          <button
            onClick={() => setActiveTab("jd")}
            className={`border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === "jd"
                ? "border-slate-400 text-slate-100"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            Job Description
          </button>
        </div>

        {/* Tab Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {activeTab === "tailored" && (
            <div className="space-y-4">
              <div className="flex items-center gap-4 rounded bg-slate-950 p-3 border border-slate-800">
                <span className="text-xs text-slate-400">ATS Score: <strong className="text-emerald-400">{Math.round((detail.ats_score || 0) * 100)}%</strong></span>
                <span className="text-xs text-slate-400">Keyword Density: <strong className="text-sky-400">{Math.round((detail.keyword_score || 0) * 100)}%</strong></span>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                {detail.tailored_resume_text || "No tailored resume generated."}
              </div>
            </div>
          )}

          {activeTab === "cover_letter" && (
            <div className="rounded border border-slate-800 bg-slate-950 p-4 font-sans text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
              {detail.cover_letter_text || "No cover letter generated."}
            </div>
          )}

          {activeTab === "original" && (
            <div className="space-y-3">
              {detail.original_resume_has_pdf && (
                <div className="flex items-center justify-between rounded bg-slate-950 p-3 border border-slate-800">
                  <span className="text-xs text-slate-300">Original Base Resume PDF uploaded</span>
                  <a
                    href={getBaseResumePdfUrl()}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded bg-slate-800 px-3 py-1 text-xs text-slate-200 hover:bg-slate-700"
                  >
                    View Original PDF ↗
                  </a>
                </div>
              )}
              <div className="rounded border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-slate-300 leading-relaxed whitespace-pre-wrap">
                {detail.original_resume_text || "No original base resume set."}
              </div>
            </div>
          )}

          {activeTab === "jd" && (
            <div className="rounded border border-slate-800 bg-slate-950 p-4 font-sans text-xs text-slate-300 leading-relaxed whitespace-pre-wrap">
              {detail.job_description || "No job description saved."}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
