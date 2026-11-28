/**
 * Data contracts matching backend Pydantic models.
 */

export interface User {
  id: number;
  email: string;
  role: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface SkillRequirement {
  name: string;
  importance: number; // 1-5
}

export interface LanguageRequirement {
  name: string;
  min_level: string;
}

export interface JobWeights {
  skills: number;
  experience: number;
  education: number;
  language: number;
}

export interface Job {
  id: number;
  owner_id: number;
  title: string;
  description: string;
  must_have_skills: SkillRequirement[];
  nice_to_have_skills: SkillRequirement[];
  required_years: number;
  education_level: "any" | "bachelor" | "master" | "phd";
  required_languages: LanguageRequirement[];
  weights: JobWeights;
  blind_mode: boolean;
  created_at: string;
  candidate_count?: number;
}

export interface JobCreatePayload {
  title: string;
  description: string;
  must_have_skills: SkillRequirement[];
  nice_to_have_skills: SkillRequirement[];
  required_years: number;
  education_level: "any" | "bachelor" | "master" | "phd";
  required_languages: LanguageRequirement[];
  weights: JobWeights;
  blind_mode: boolean;
}

export interface JobParseDescriptionResponse {
  title?: string;
  must_have_skills: SkillRequirement[];
  nice_to_have_skills: SkillRequirement[];
  required_years: number;
  education_level: "any" | "bachelor" | "master" | "phd";
  required_languages: LanguageRequirement[];
}

export interface Identity {
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  raw_evidence?: string | null;
}

export interface EducationItem {
  degree?: string | null;
  field?: string | null;
  institution?: string | null;
  start_year?: number | null;
  end_year?: number | null;
  evidence?: string | null;
}

export interface ExperienceItem {
  title?: string | null;
  employer?: string | null;
  start?: string | null;
  end?: string | null;
  months: number;
  responsibilities_text?: string | null;
  evidence?: string | null;
}

export interface LanguageItem {
  name: string;
  level?: string | null;
  evidence?: string | null;
}

export interface ProjectItem {
  name: string;
  description?: string | null;
  evidence?: string | null;
}

export interface CandidateProfile {
  education: EducationItem[];
  experience: ExperienceItem[];
  skills: string[];
  languages: LanguageItem[];
  certificates: string[];
  projects: ProjectItem[];
  total_relevant_months: number;
  verified_by_hr?: boolean;
}

export interface RequirementExplanation {
  requirement: string;
  status: "matched" | "partial" | "missing";
  evidence_snippet?: string | null;
  source_field?: string | null;
}

export interface Subscores {
  skills: number;
  experience: number;
  education: number;
  language: number;
}

export interface KnockoutResult {
  passed: boolean;
  failed_requirements: string[];
}

export interface Score {
  id: number;
  candidate_id: number;
  job_id: number;
  method: "A" | "B" | "C" | "D";
  total: number;
  subscores: Subscores;
  knockout: KnockoutResult;
  explanation: RequirementExplanation[];
  blind_mode_used: boolean;
  model_version: string;
  created_at: string;
}

export interface Candidate {
  id: number;
  job_id: number;
  source_filename: string;
  status: "queued" | "extracting" | "parsing" | "scoring" | "done" | "needs_review" | "failed";
  error_message?: string | null;
  parse_confidence: number;
  duplicate_of?: number | null;
  identity: Identity;
  profile: CandidateProfile;
  raw_text?: string | null;
  redacted_raw_text?: string | null;
  created_at: string;
  display_label?: string;
  decision?: string;
  decision_note?: string;
  scores?: Score[];
  is_blind?: boolean;
}

export interface CandidateListItem {
  id: number;
  job_id: number;
  source_filename: string;
  status: "queued" | "extracting" | "parsing" | "scoring" | "done" | "needs_review" | "failed";
  error_message?: string | null;
  parse_confidence: number;
  duplicate_of?: number | null;
  display_label: string;
  identity?: Identity | null;
  profile: CandidateProfile;
  created_at: string;
  decision?: string;
}

export interface RankedCandidateItem {
  rank: number;
  candidate_id: number;
  display_label: string;
  identity?: Identity | null;
  total_score: number;
  subscores: Subscores;
  knockout: KnockoutResult;
  matched_skills: string[];
  missing_must_haves: string[];
  parse_confidence: number;
  decision: string;
  duplicate_of?: number | null;
  status: string;
  method: "A" | "B" | "C" | "D";
  model_version: string;
  explanation: RequirementExplanation[];
}

export interface RankingResponse {
  job_id: number;
  job_title: string;
  method: "A" | "B" | "C" | "D";
  blind_mode: boolean;
  total_candidates: number;
  knockout_pass_count: number;
  knockout_fail_count: number;
  rankings: RankedCandidateItem[];
}

export interface FileProgressItem {
  id: number;
  filename: string;
  status: "queued" | "extracting" | "parsing" | "scoring" | "done" | "needs_review" | "failed";
  error_message?: string | null;
  duplicate_of?: number | null;
  parse_confidence: number;
}

export interface UploadProgressResponse {
  job_id: number;
  total_files: number;
  counts: Record<string, number>;
  files: FileProgressItem[];
}

export interface PublicConfig {
  project_name: string;
  llm_provider: string;
  llm_model: string;
  is_external_llm: boolean;
  max_file_size_mb: number;
  max_files_per_upload: number;
  ocr_enabled: boolean;
  parse_confidence_threshold: number;
  data_retention_days: number;
}

export interface AuditLogItem {
  id: number;
  user_id?: number | null;
  action: string;
  entity_type: string;
  entity_id?: number | null;
  old_value?: Record<string, any> | null;
  new_value?: Record<string, any> | null;
  created_at: string;
}
