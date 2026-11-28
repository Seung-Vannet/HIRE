/**
 * Unified API endpoints export.
 */

import { apiClient } from "./client";
import {
  User,
  TokenResponse,
  Job,
  JobCreatePayload,
  JobParseDescriptionResponse,
  Candidate,
  CandidateListItem,
  RankingResponse,
  UploadProgressResponse,
  PublicConfig,
  Identity,
  CandidateProfile,
  AuditLogItem,
} from "./types";

// Auth
export async function apiLogin(email: string, password: string): Promise<TokenResponse> {
  return apiClient<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function apiRegister(email: string, password: string): Promise<User> {
  return apiClient<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function apiGetMe(): Promise<User> {
  return apiClient<User>("/auth/me");
}

// Jobs
export async function apiGetJobs(): Promise<Job[]> {
  return apiClient<Job[]>("/jobs");
}

export async function apiGetJob(jobId: number): Promise<Job> {
  return apiClient<Job>(`/jobs/${jobId}`);
}

export async function apiCreateJob(payload: JobCreatePayload): Promise<Job> {
  return apiClient<Job>("/jobs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function apiUpdateJob(jobId: number, payload: Partial<JobCreatePayload>): Promise<Job> {
  return apiClient<Job>(`/jobs/${jobId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function apiDeleteJob(jobId: number): Promise<void> {
  return apiClient<void>(`/jobs/${jobId}`, {
    method: "DELETE",
  });
}

export async function apiParseDescription(description: string): Promise<JobParseDescriptionResponse> {
  return apiClient<JobParseDescriptionResponse>("/jobs/parse-description", {
    method: "POST",
    body: JSON.stringify({ description }),
  });
}

// Candidates & Uploads
export async function apiUploadFiles(jobId: number, files: File[]): Promise<{ batch_id: string; candidate_ids: number[] }> {
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }
  return apiClient<{ batch_id: string; candidate_ids: number[] }>(`/jobs/${jobId}/uploads`, {
    method: "POST",
    body: formData,
  });
}

export async function apiGetJobProgress(jobId: number): Promise<UploadProgressResponse> {
  return apiClient<UploadProgressResponse>(`/jobs/${jobId}/progress`);
}

export async function apiGetCandidates(
  jobId: number,
  params?: { status?: string; skill?: string; blind?: boolean }
): Promise<CandidateListItem[]> {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.skill) query.set("skill", params.skill);
  if (params?.blind !== undefined) query.set("blind", String(params.blind));
  return apiClient<CandidateListItem[]>(`/jobs/${jobId}/candidates?${query.toString()}`);
}

export async function apiGetCandidate(candidateId: number): Promise<Candidate> {
  return apiClient<Candidate>(`/candidates/${candidateId}`);
}

export async function apiUpdateCandidateProfile(
  candidateId: number,
  payload: { identity?: Identity; profile?: CandidateProfile }
): Promise<Candidate> {
  return apiClient<Candidate>(`/candidates/${candidateId}/profile`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function apiDeleteCandidate(candidateId: number): Promise<void> {
  return apiClient<void>(`/candidates/${candidateId}`, {
    method: "DELETE",
  });
}

// Scoring & Ranking
export async function apiGetRanking(
  jobId: number,
  method: string = "C",
  blind?: boolean
): Promise<RankingResponse> {
  const query = new URLSearchParams();
  query.set("method", method);
  if (blind !== undefined) query.set("blind", String(blind));
  return apiClient<RankingResponse>(`/jobs/${jobId}/ranking?${query.toString()}`);
}

export async function apiRescoreJob(
  jobId: number,
  methods: string[] = ["C"],
  blindMode?: boolean
): Promise<{ job_id: number; scores_updated: number }> {
  return apiClient<{ job_id: number; scores_updated: number }>(`/jobs/${jobId}/rescore`, {
    method: "POST",
    body: JSON.stringify({ methods, blind_mode: blindMode }),
  });
}

// Decisions
export async function apiSubmitDecision(
  candidateId: number,
  status: "shortlisted" | "interview" | "not_shortlisted",
  note: string = ""
): Promise<any> {
  return apiClient<any>(`/candidates/${candidateId}/decision`, {
    method: "POST",
    body: JSON.stringify({ status, note }),
  });
}

export async function apiRetryCandidate(candidateId: number): Promise<Candidate> {
  return apiClient<Candidate>(`/candidates/${candidateId}/retry`, {
    method: "POST",
  });
}

export function apiExportJobUrl(
  jobId: number,
  method: string = "C",
  format: "csv" | "xlsx" = "csv"
): string {
  const token = typeof window !== "undefined" ? localStorage.getItem("cv_screener_token") || "" : "";
  const tokenParam = token ? `&token=${encodeURIComponent(token)}` : "";
  return `/api/jobs/${jobId}/export?format=${format}&method=${method}${tokenParam}`;
}

// Audit Logs
export async function apiGetAuditLogs(params?: {
  entity_type?: string;
  action?: string;
  limit?: number;
  offset?: number;
}): Promise<AuditLogItem[]> {
  const query = new URLSearchParams();
  if (params?.entity_type) query.set("entity_type", params.entity_type);
  if (params?.action) query.set("action", params.action);
  if (params?.limit) query.set("limit", String(params.limit));
  if (params?.offset) query.set("offset", String(params.offset));
  return apiClient<AuditLogItem[]>(`/audit?${query.toString()}`);
}

// Admin / Config
export async function apiGetConfig(): Promise<PublicConfig> {
  return apiClient<PublicConfig>("/config");
}
