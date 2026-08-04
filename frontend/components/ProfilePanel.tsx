"use client";

import { useEffect, useState } from "react";
import { fetchProfile, getBaseResumePdfUrl, updateProfile, uploadBaseResumePdf, UserProfile } from "@/lib/api";

function toList(csv: string | null): string {
  return csv ? csv.split(",").filter(Boolean).join(", ") : "";
}

function toArray(input: string): string[] {
  return input
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function ProfilePanel({ onSaved }: { onSaved?: () => void }) {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [pdfStatus, setPdfStatus] = useState("");
  const [hasPdf, setHasPdf] = useState(false);
  const [savedMessage, setSavedMessage] = useState("");
  const [error, setError] = useState("");

  const [resumeText, setResumeText] = useState("");
  const [roles, setRoles] = useState("");
  const [locations, setLocations] = useState("");
  const [skills, setSkills] = useState("");
  const [minExperience, setMinExperience] = useState<string>("");
  const [remoteOnly, setRemoteOnly] = useState(false);

  useEffect(() => {
    load();
  }, []);

  async function load() {
    setLoading(true);
    try {
      const profile: UserProfile = await fetchProfile();
      setResumeText(profile.base_resume_text || "");
      setHasPdf(Boolean(profile.base_resume_pdf_path));
      setRoles(toList(profile.target_roles));
      setLocations(toList(profile.target_locations));
      setSkills(toList(profile.target_skills));
      setMinExperience(profile.min_experience_years?.toString() || "");
      setRemoteOnly(profile.remote_only);
    } catch {
      setError("Could not load profile.");
    } finally {
      setLoading(false);
    }
  }

  async function handlePdfUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a PDF file (.pdf).");
      return;
    }

    setUploadingPdf(true);
    setError("");
    setPdfStatus("");

    try {
      const profile = await uploadBaseResumePdf(file);
      setResumeText(profile.base_resume_text || "");
      setHasPdf(true);
      setPdfStatus(`Saved "${profile.base_resume_filename}" and extracted its text for tailoring.`);
    } catch (err: any) {
      const errMsg = err?.response?.data?.detail || "Failed to extract text from PDF.";
      setError(errMsg);
    } finally {
      setUploadingPdf(false);
      e.target.value = "";
    }
  }

  async function handleSave() {
    setSaving(true);
    setError("");
    setSavedMessage("");
    try {
      await updateProfile({
        base_resume_text: resumeText,
        target_roles: toArray(roles),
        target_locations: toArray(locations),
        target_skills: toArray(skills),
        min_experience_years: minExperience ? Number(minExperience) : null,
        remote_only: remoteOnly,
      });
      setSavedMessage("Saved.");
      onSaved?.();
    } catch {
      setError("Save failed. Check the backend logs.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="text-sm text-slate-500">Loading profile…</p>;
  }

  return (
    <div className="space-y-4 rounded border border-slate-800 bg-slate-900 p-4">
      <div>
        <h2 className="text-lg font-semibold">Your profile</h2>
        <p className="text-xs text-slate-500">
          This drives everything: job discovery filters on roles/locations below, and resume
          tailoring rewrites strictly from the resume text below — nothing gets invented beyond it.
        </p>
      </div>

      <div>
        <div className="mb-2 flex flex-col gap-2 rounded border border-dashed border-slate-700 bg-slate-950/60 p-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
              <svg className="h-4 w-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
              Upload Base Resume (PDF)
            </div>
            <label className="cursor-pointer rounded bg-emerald-700 px-3 py-1 text-xs font-medium text-white transition hover:bg-emerald-600 disabled:opacity-50">
              {uploadingPdf ? "Parsing PDF..." : "Select PDF File"}
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                disabled={uploadingPdf}
                onChange={handlePdfUpload}
              />
            </label>
          </div>
          {pdfStatus && <p className="text-xs text-emerald-400">{pdfStatus}</p>}
        </div>

        <label className="mb-1 block text-xs text-slate-400">
          Base resume text (parsed from PDF or manually edited)
        </label>
        <textarea
          className="hidden"
          value={resumeText}
          onChange={(e) => setResumeText(e.target.value)}
          placeholder="Upload a PDF above or paste your resume text here — roles, companies, dates, bullet points, skills..."
        />
        {hasPdf && <a href={getBaseResumePdfUrl()} target="_blank" rel="noreferrer" className="mt-2 inline-block text-xs text-sky-400 hover:text-sky-300">View or download original PDF</a>}
        <p className="mt-2 text-xs text-slate-500">Tailoring uses the extracted PDF text saved with your profile.</p>
        {resumeText && <details className="mt-2 rounded border border-slate-800 bg-slate-950 p-3"><summary className="cursor-pointer text-xs text-slate-400">View extracted resume text</summary><pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap text-xs text-slate-300">{resumeText}</pre></details>}
      </div>


      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs text-slate-400">Target roles (comma-separated)</label>
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            value={roles}
            onChange={(e) => setRoles(e.target.value)}
            placeholder="platform engineer, cloud infrastructure engineer"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Target locations (comma-separated)</label>
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            value={locations}
            onChange={(e) => setLocations(e.target.value)}
            placeholder="remote, delhi, noida, bengaluru"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Key skills (comma-separated)</label>
          <input
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            value={skills}
            onChange={(e) => setSkills(e.target.value)}
            placeholder="terraform, kubernetes, aks, azure, iam"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Minimum years of experience (optional)</label>
          <input
            type="number"
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            value={minExperience}
            onChange={(e) => setMinExperience(e.target.value)}
            placeholder="e.g. 1"
          />
        </div>
      </div>

      <label className="flex items-center gap-2 text-sm text-slate-300">
        <input type="checkbox" checked={remoteOnly} onChange={(e) => setRemoteOnly(e.target.checked)} />
        Remote only
      </label>

      <div className="flex items-center gap-3">
        <button
          disabled={saving}
          onClick={handleSave}
          className="rounded bg-emerald-600 px-4 py-2 text-sm font-medium hover:bg-emerald-500 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save profile"}
        </button>
        {savedMessage && <span className="text-sm text-emerald-400">{savedMessage}</span>}
        {error && <span className="text-sm text-red-400">{error}</span>}
      </div>
    </div>
  );
}
