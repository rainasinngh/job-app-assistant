import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL: API_BASE_URL });

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = window.localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  base_resume_text: string | null;
  base_resume_pdf_path: string | null;
  base_resume_filename: string | null;
  target_roles: string | null;
  target_locations: string | null;
  target_skills: string | null;
  min_experience_years: number | null;
  remote_only: boolean;
}

export interface Job {
  id: string;
  source: string;
  title: string;
  company: string;
  location: string | null;
  remote: boolean;
  work_mode?: string | null;
  job_type?: string | null;
  experience_level?: string | null;
  apply_url: string;
  description?: string | null;
  posted_at: string | null;
  discovered_at: string;
  match_score: number | null;
  keyword_score: number | null;
  ats_score: number | null;
  missing_skills: string | null;
}

export interface Resume {
  id: string;
  job_id: string | null;
  label: string;
  tailored_text: string;
  summary: string | null;
  skills_order: string | null;
  ats_score: number | null;
  keyword_score: number | null;
  pdf_path?: string | null;
  ai_version?: string | null;
  created_at: string;
}

export interface ApplicationRecord {
  id: string;
  job_id: string;
  resume_id: string | null;
  status: string;
  cover_letter_text?: string | null;
  cover_letter_pdf_path?: string | null;
  ai_version?: string | null;
  notes: string | null;
  applied_at: string | null;
  status_updated_at: string;
  created_at: string;
}

export interface TailorPreviewResponse {
  job_id: string | null;
  job_title: string;
  company: string;
  job_description: string;
  apply_url: string;
  original_resume_text: string;
  tailored_resume_text: string;
  summary: string;
  skills_order: string;
  ats_score: number;
  keyword_score: number;
  cover_letter_text: string;
  ai_version: string;
}

export interface TailoringTask {
  id: string; job_id: string | null; workflow: "job" | "manual";
  status: "queued" | "running" | "complete" | "approved" | "cancelled" | "failed";
  progress_step: string; progress_percent: number; error: string | null;
  job_title: string; company: string; job_description: string; apply_url: string;
  original_resume_text: string; tailored_resume_text: string | null; cover_letter_text: string | null;
  summary: string | null; skills_order: string | null; ats_score: number | null; keyword_score: number | null;
  ai_version: string | null; resume_id: string | null; resume_pdf_path: string | null; cover_letter_pdf_path: string | null;
}

export interface ApplicationDetail {
  id: string;
  status: string;
  company: string;
  title: string;
  apply_url: string;
  job_description: string;
  location: string;
  remote: boolean;
  original_resume_text: string;
  original_resume_has_pdf: boolean;
  tailored_resume_id: string | null;
  tailored_resume_text: string;
  tailored_resume_summary: string;
  tailored_resume_has_pdf: boolean;
  ats_score: number | null;
  keyword_score: number | null;
  cover_letter_text: string;
  cover_letter_has_pdf: boolean;
  ai_version: string;
  notes: string | null;
  applied_at: string | null;
  created_at: string;
  status_updated_at: string;
}

export interface DashboardStats {
  total_jobs_found: number;
  total_applied: number;
  pending: number;
  rejected: number;
  interview: number;
  offer: number;
  failed: number;
  duplicate: number;
  withdrawn: number;
  applications_by_day: Record<string, number>;
  applications_by_week: Record<string, number>;
  applications_by_month: Record<string, number>;
}

export async function fetchProfile(): Promise<UserProfile> {
  const { data } = await api.get("/api/auth/me");
  return data;
}

export async function updateProfile(profile: {
  base_resume_text: string;
  target_roles: string[];
  target_locations: string[];
  target_skills: string[];
  min_experience_years: number | null;
  remote_only: boolean;
}): Promise<UserProfile> {
  const { data } = await api.put("/api/auth/me/profile", profile);
  return data;
}

export async function registerUser(email: string, password: string, fullName: string): Promise<UserProfile> {
  const { data } = await api.post("/api/auth/register", {
    email,
    password,
    full_name: fullName,
  });
  return data;
}

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);
  const { data } = await api.post("/api/auth/login", form, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  window.localStorage.setItem("access_token", data.access_token);
  return data.access_token;
}

export async function fetchJobs(params?: {
  min_match_score?: number;
  work_mode?: string;
  query?: string;
  location?: string;
  posted_within?: string;
}): Promise<Job[]> {
  const { data } = await api.get("/api/jobs", { params });
  return data;
}

export async function discoverJobs(): Promise<{ found: number; created: number; duplicates: number }> {
  const { data } = await api.post("/api/jobs/discover", {});
  return data;
}

export async function scoreJob(jobId: string): Promise<Job> {
  const { data } = await api.post(`/api/jobs/${jobId}/score`);
  return data;
}

export async function tailorPreview(payload: {
  job_id?: string;
  job_title?: string;
  company?: string;
  job_description?: string;
  apply_url?: string;
}): Promise<TailorPreviewResponse> {
  const { data } = await api.post("/api/resumes/tailor-preview", payload);
  return data;
}

export async function createTailoringTask(payload: { job_id?: string; job_title?: string; company?: string; job_description?: string; apply_url?: string; workflow: "job" | "manual" }): Promise<TailoringTask> {
  const { data } = await api.post("/api/tailoring-tasks", payload); return data;
}
export async function fetchTailoringTask(id: string): Promise<TailoringTask> {
  const { data } = await api.get(`/api/tailoring-tasks/${id}`); return data;
}
export async function regenerateTailoringTask(id: string): Promise<TailoringTask> {
  const { data } = await api.post(`/api/tailoring-tasks/${id}/regenerate`); return data;
}
export async function cancelTailoringTask(id: string): Promise<TailoringTask> {
  const { data } = await api.post(`/api/tailoring-tasks/${id}/cancel`); return data;
}
export async function approveTailoringTask(id: string, payload: { tailored_resume_text?: string; cover_letter_text?: string }) {
  const { data } = await api.post(`/api/tailoring-tasks/${id}/approve`, payload); return data;
}

export async function approveApplication(payload: {
  job_id?: string;
  job_title: string;
  company: string;
  job_description?: string;
  apply_url?: string;
  tailored_resume_text: string;
  summary?: string;
  skills_order?: string;
  ats_score?: number;
  keyword_score?: number;
  cover_letter_text?: string;
  ai_version?: string;
}): Promise<ApplicationRecord> {
  const { data } = await api.post("/api/applications/approve", payload);
  return data;
}

export async function fetchResumes(): Promise<Resume[]> {
  const { data } = await api.get("/api/resumes");
  return data;
}

export async function fetchApplications(): Promise<ApplicationRecord[]> {
  const { data } = await api.get("/api/applications");
  return data;
}

export async function fetchApplicationDetails(id: string): Promise<ApplicationDetail> {
  const { data } = await api.get(`/api/applications/${id}/details`);
  return data;
}

export async function createApplication(jobId: string, resumeId?: string): Promise<ApplicationRecord> {
  const { data } = await api.post("/api/applications", { job_id: jobId, resume_id: resumeId });
  return data;
}

export async function updateApplicationStatus(id: string, status: string): Promise<ApplicationRecord> {
  const { data } = await api.patch(`/api/applications/${id}/status`, { status });
  return data;
}

export async function fetchDashboardStats(): Promise<DashboardStats> {
  const { data } = await api.get("/api/dashboard/stats");
  return data;
}

export async function uploadBaseResumePdf(file: File): Promise<UserProfile> {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post("/api/auth/me/base-resume/pdf", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function parseResumePdf(file: File): Promise<{ filename: string; extracted_text: string; char_count: number }> {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post("/api/resumes/parse-pdf", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export function getBaseResumePdfUrl(): string {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("access_token") : "";
  return `${API_BASE_URL}/api/auth/me/base-resume/pdf?token=${token}`;
}

export function getTailoredResumePdfUrl(resumeId: string): string {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("access_token") : "";
  return `${API_BASE_URL}/api/resumes/${resumeId}/pdf?token=${token}`;
}

export function getCoverLetterPdfUrl(applicationId: string): string {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("access_token") : "";
  return `${API_BASE_URL}/api/applications/${applicationId}/cover-letter/pdf?token=${token}`;
}

export function getTailoringTaskPdfUrl(taskId: string, document: "resume" | "cover-letter"): string {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("access_token") : "";
  return `${API_BASE_URL}/api/tailoring-tasks/${taskId}/${document}/pdf?token=${token}`;
}
