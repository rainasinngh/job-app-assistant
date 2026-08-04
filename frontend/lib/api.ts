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

export interface Job {
  id: string;
  source: string;
  title: string;
  company: string;
  location: string | null;
  remote: boolean;
  apply_url: string;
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
  created_at: string;
}

export interface ApplicationRecord {
  id: string;
  job_id: string;
  resume_id: string | null;
  status: string;
  notes: string | null;
  applied_at: string | null;
  status_updated_at: string;
  created_at: string;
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

export async function fetchJobs(minMatchScore?: number): Promise<Job[]> {
  const { data } = await api.get("/api/jobs", { params: { min_match_score: minMatchScore } });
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

export async function tailorResume(jobId: string): Promise<Resume> {
  const { data } = await api.post("/api/resumes/tailor", { job_id: jobId });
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
