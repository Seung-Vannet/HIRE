import React, { useState, useMemo } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  FileText,
  Download,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  Briefcase,
  GraduationCap,
  Languages,
  Award,
  FolderGit2,
  Sliders,
  Save,
  Search,
  Check,
  UserCheck,
  UserX,
  HelpCircle,
  EyeOff,
  Eye,
  Plus,
  Trash2,
  ExternalLink,
} from "lucide-react";
import {
  apiGetCandidate,
  apiGetJob,
  apiUpdateCandidateProfile,
  apiSubmitDecision,
} from "../api";
import {
  Candidate,
  Job,
  CandidateProfile,
  RequirementExplanation,
  Score,
} from "../api/types";
import { StatusChip } from "../components/StatusChip";
import { ScoreBar } from "../components/ScoreBar";
import { KnockoutBadge } from "../components/KnockoutBadge";

export const CandidateDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const candidateId = parseInt(id || "0", 10);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Highlight state in raw text
  const [activeHighlight, setActiveHighlight] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>("");

  // HR Decision state
  const [decisionStatus, setDecisionStatus] = useState<string>("");
  const [decisionNote, setDecisionNote] = useState<string>("");
  const [decisionSuccess, setDecisionSuccess] = useState<boolean>(false);

  // Editable Profile state
  const [isEditingProfile, setIsEditingProfile] = useState<boolean>(false);
  const [editedSkills, setEditedSkills] = useState<string[]>([]);
  const [newSkillInput, setNewSkillInput] = useState<string>("");
  const [profileSaveSuccess, setProfileSaveSuccess] = useState<boolean>(false);

  // 1. Fetch Candidate
  const {
    data: candidate,
    isLoading: isLoadingCandidate,
    isError: isCandidateError,
  } = useQuery<Candidate>({
    queryKey: ["candidate", candidateId],
    queryFn: () => apiGetCandidate(candidateId),
    enabled: !isNaN(candidateId) && candidateId > 0,
  });

  // Sync decision and profile when candidate loads
  React.useEffect(() => {
    if (candidate) {
      setDecisionStatus(candidate.decision || "new");
      setDecisionNote(candidate.decision_note || "");
      setEditedSkills(candidate.profile?.skills || []);
    }
  }, [candidate]);

  // 2. Fetch Job
  const { data: job } = useQuery<Job>({
    queryKey: ["job", candidate?.job_id],
    queryFn: () => apiGetJob(candidate!.job_id),
    enabled: Boolean(candidate?.job_id),
  });

  // Decision Mutation
  const decisionMutation = useMutation({
    mutationFn: (newStatus: "shortlisted" | "interview" | "not_shortlisted") =>
      apiSubmitDecision(candidateId, newStatus, decisionNote),
    onSuccess: (_, newStatus) => {
      setDecisionStatus(newStatus);
      setDecisionSuccess(true);
      setTimeout(() => setDecisionSuccess(false), 3000);
      queryClient.invalidateQueries({ queryKey: ["candidate", candidateId] });
      queryClient.invalidateQueries({ queryKey: ["ranking", candidate?.job_id] });
    },
  });

  // Profile Update Mutation
  const updateProfileMutation = useMutation({
    mutationFn: (updatedProfile: CandidateProfile) =>
      apiUpdateCandidateProfile(candidateId, { profile: updatedProfile }),
    onSuccess: () => {
      setProfileSaveSuccess(true);
      setIsEditingProfile(false);
      setTimeout(() => setProfileSaveSuccess(false), 3000);
      queryClient.invalidateQueries({ queryKey: ["candidate", candidateId] });
      queryClient.invalidateQueries({ queryKey: ["ranking", candidate?.job_id] });
    },
  });

  const handleSaveProfile = () => {
    if (!candidate) return;
    const updated: CandidateProfile = {
      ...candidate.profile,
      skills: editedSkills,
      verified_by_hr: true,
    };
    updateProfileMutation.mutate(updated);
  };

  const handleAddSkill = () => {
    const trimmed = newSkillInput.trim();
    if (trimmed && !editedSkills.some((s) => s.toLowerCase() === trimmed.toLowerCase())) {
      setEditedSkills([...editedSkills, trimmed]);
      setNewSkillInput("");
    }
  };

  const handleRemoveSkill = (skillToRemove: string) => {
    setEditedSkills(editedSkills.filter((s) => s !== skillToRemove));
  };

  // Find preferred score (Method C primary, else first)
  const primaryScore = useMemo<Score | undefined>(() => {
    if (!candidate?.scores || candidate.scores.length === 0) return undefined;
    return (
      candidate.scores.find((s) => s.method === "C") ||
      candidate.scores.find((s) => s.method === "B") ||
      candidate.scores[0]
    );
  }, [candidate]);

  const isCandidateBlind = Boolean(
    (job?.blind_mode ?? true) &&
    decisionStatus !== "shortlisted" &&
    decisionStatus !== "interview"
  );

  // Highlighting CV text logic
  const highlightedRawText = useMemo(() => {
    const raw = isCandidateBlind
      ? (candidate?.redacted_raw_text || candidate?.raw_text || "")
      : (candidate?.raw_text || "");
    if (!raw) return <span className="text-slate-400 italic">No text extracted.</span>;

    const termToHighlight = (activeHighlight || searchTerm).trim().toLowerCase();
    if (!termToHighlight) {
      return <span>{raw}</span>;
    }

    // Split text keeping matches
    const parts = raw.split(new RegExp(`(${termToHighlight.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"));
    return parts.map((part, index) =>
      part.toLowerCase() === termToHighlight ? (
        <mark
          key={index}
          className="bg-amber-200 text-amber-900 px-0.5 rounded font-semibold"
        >
          {part}
        </mark>
      ) : (
        <span key={index}>{part}</span>
      )
    );
  }, [candidate?.raw_text, candidate?.redacted_raw_text, isCandidateBlind, activeHighlight, searchTerm]);

  if (isLoadingCandidate) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mr-3"></div>
        <span>Loading candidate dossier...</span>
      </div>
    );
  }

  if (isCandidateError || !candidate) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 space-y-3">
        <h2 className="text-lg font-bold">Candidate Not Found</h2>
        <p className="text-sm">Could not find candidate #{candidateId}.</p>
        <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm font-semibold text-rose-800 underline">
          <ArrowLeft className="w-4 h-4" /> Back to Jobs
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      {/* Top Breadcrumb & Actions Bar */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <Link
            to={`/jobs/${candidate.job_id}`}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-navy transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Job: {job?.title || `#${candidate.job_id}`}
          </Link>

          <span className="text-xs text-slate-400 font-mono">
            Candidate ID: #{candidate.id}
          </span>
        </div>

        {/* Candidate Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-3 border-b border-slate-200">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-navy">
                {isCandidateBlind
                  ? `Candidate #${candidate.id}`
                  : (candidate.identity?.name || candidate.display_label || `Candidate #${candidate.id}`)}
              </h1>
              {isCandidateBlind ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200">
                  <EyeOff className="w-3.5 h-3.5" />
                  Blind Screening Active
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <Eye className="w-3.5 h-3.5" />
                  Identity Unmasked
                </span>
              )}
              {candidate.profile?.verified_by_hr && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  HR Verified
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-1 flex items-center gap-2">
              <span>Source File: <strong className="font-mono text-slate-700">{candidate.source_filename}</strong></span>
              <span>•</span>
              <span>Uploaded: {new Date(candidate.created_at).toLocaleString()}</span>
            </p>
          </div>

          {/* Download Original File */}
          <div className="flex items-center gap-2">
            {isCandidateBlind ? (
              <button
                disabled
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-slate-100 text-xs font-semibold text-slate-400 cursor-not-allowed shadow-none"
                title="Original CV download is locked during Blind Screening to prevent bias. Shortlist candidate to unlock."
              >
                <EyeOff className="w-3.5 h-3.5 text-slate-400" />
                Original CV (Blind Mode Locked)
              </button>
            ) : (
              <a
                href={`/api/candidates/${candidate.id}/file?token=${encodeURIComponent(localStorage.getItem("cv_screener_token") || "")}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition-colors shadow-sm"
              >
                <Download className="w-3.5 h-3.5" />
                Download Original CV
              </a>
            )}
          </div>
        </div>
      </div>

      {/* Unmasked Identity Contact Info Banner (when shortlisted or interviewed) */}
      {!isCandidateBlind && (candidate.identity?.email || candidate.identity?.phone || candidate.identity?.location) && (
        <div className="p-3.5 bg-sky-50 border border-sky-200 rounded-lg text-xs space-y-1.5">
          <div className="text-[11px] font-bold text-sky-900 uppercase tracking-wider flex items-center gap-1.5">
            <UserCheck className="w-4 h-4 text-sky-600" />
            Candidate Contact Details (Unmasked)
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-1">
            <div>
              <span className="text-[10px] text-slate-500 uppercase font-semibold">Email:</span>{" "}
              <span className="font-mono font-medium text-navy">{candidate.identity?.email || "N/A"}</span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase font-semibold">Phone:</span>{" "}
              <span className="font-mono font-medium text-navy">{candidate.identity?.phone || "N/A"}</span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase font-semibold">Location:</span>{" "}
              <span className="font-medium text-navy">{candidate.identity?.location || "N/A"}</span>
            </div>
          </div>
        </div>
      )}

      {/* Blind Mode Active Explanatory Banner */}
      {isCandidateBlind && (
        <div className="p-3 bg-indigo-50/70 border border-indigo-200 rounded-lg text-indigo-900 text-xs flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <EyeOff className="w-4 h-4 text-indigo-600 flex-shrink-0" />
            <span>
              <strong>Blind Screening Active:</strong> Candidate name, contact details, and gender markers are redacted from the CV on the left and profile cards to ensure unbiased assessment. Submitting a decision to <em>Shortlist</em> or <em>Invite to Interview</em> will unmask the candidate's identity.
            </span>
          </div>
        </div>
      )}

      {/* Mandatory Decision Support Disclaimer */}
      <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900 text-xs flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
          <span>
            <strong>Human Decision Required:</strong> Scores and explanations are AI-assisted decision support. The system never rejects anyone automatically. HR makes all final recruitment decisions.
          </span>
        </div>
        <span className="text-[11px] font-semibold text-amber-800 bg-amber-100/70 px-2 py-0.5 rounded">
          Status: {decisionStatus.toUpperCase()}
        </span>
      </div>

      {/* Parse Confidence Warning if < 0.60 */}
      {candidate.parse_confidence < 0.6 && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-rose-800 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0" />
          <span>
            <strong>Low Parse Confidence ({(candidate.parse_confidence * 100).toFixed(0)}%):</strong> Some dates or required fields may be incomplete or reversed. Please verify the profile against the raw CV text on the left.
          </span>
        </div>
      )}

      {/* Main 2-Column Split: Left = Raw CV with Evidence, Right = Explainable Scoring & Profile */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* ================= LEFT COLUMN: RAW CV & EVIDENCE VIEWER (5 cols) ================= */}
        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex flex-col h-[750px]">
          <div className="p-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-teal" />
              <h2 className="text-xs font-bold text-navy uppercase tracking-wider">
                Original CV Raw Text
              </h2>
            </div>
            {activeHighlight && (
              <button
                onClick={() => setActiveHighlight(null)}
                className="text-[11px] text-rose-600 hover:underline font-semibold"
              >
                Clear Highlight
              </button>
            )}
          </div>

          {/* Search within CV */}
          <div className="p-2 border-b border-slate-100 bg-white">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
              <input
                type="text"
                placeholder="Find phrase in CV text..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-8 pr-3 py-1 text-xs rounded border border-slate-200 focus:outline-none focus:ring-1 focus:ring-teal"
              />
            </div>
          </div>

          {/* Scrollable Text View */}
          <div className="flex-1 p-4 overflow-y-auto text-xs font-mono text-slate-700 leading-relaxed whitespace-pre-wrap select-text bg-slate-50/30">
            {highlightedRawText}
          </div>
        </div>

        {/* ================= RIGHT COLUMN: SCORING & EXPLAINABLE PROFILE (7 cols) ================= */}
        <div className="lg:col-span-7 space-y-6">
          {/* Card 1: Score & Method Comparison */}
          {primaryScore && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-bold text-navy flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-teal" />
                    Overall Match Score (Method {primaryScore.method})
                  </h2>
                  <p className="text-xs text-slate-500">
                    Calculated using {primaryScore.model_version}.
                  </p>
                </div>
                <KnockoutBadge knockout={primaryScore.knockout} />
              </div>

              {/* Total Score Bar */}
              <ScoreBar
                score={primaryScore.total}
                subscores={primaryScore.subscores}
                showSubscores={true}
              />

              {/* Subscores breakdown list */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 text-center text-xs">
                <div className="p-2 bg-slate-50 rounded border border-slate-100">
                  <div className="text-[10px] text-slate-400 font-semibold uppercase">Skills</div>
                  <div className="text-sm font-bold text-teal-dark font-mono">
                    {Math.round(primaryScore.subscores.skills * 100)}%
                  </div>
                </div>
                <div className="p-2 bg-slate-50 rounded border border-slate-100">
                  <div className="text-[10px] text-slate-400 font-semibold uppercase">Experience</div>
                  <div className="text-sm font-bold text-teal-dark font-mono">
                    {Math.round(primaryScore.subscores.experience * 100)}%
                  </div>
                </div>
                <div className="p-2 bg-slate-50 rounded border border-slate-100">
                  <div className="text-[10px] text-slate-400 font-semibold uppercase">Education</div>
                  <div className="text-sm font-bold text-teal-dark font-mono">
                    {Math.round(primaryScore.subscores.education * 100)}%
                  </div>
                </div>
                <div className="p-2 bg-slate-50 rounded border border-slate-100">
                  <div className="text-[10px] text-slate-400 font-semibold uppercase">Language</div>
                  <div className="text-sm font-bold text-teal-dark font-mono">
                    {Math.round(primaryScore.subscores.language * 100)}%
                  </div>
                </div>
              </div>

              {/* Method comparison table (if multiple methods scored) */}
              {candidate.scores && candidate.scores.length > 1 && (
                <div className="pt-2 border-t border-slate-100">
                  <div className="text-[11px] font-semibold text-slate-500 uppercase mb-2">
                    Method Comparison
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                    {candidate.scores.map((sc) => (
                      <div key={sc.id} className="p-2 bg-slate-50 rounded border border-slate-200">
                        <span className="font-semibold text-slate-700">Method {sc.method}:</span>
                        <span className="font-mono font-bold text-navy ml-1.5">
                          {Math.round(sc.total * 100)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Card 2: Requirement Match Explanations (Explainability Core!) */}
          {primaryScore?.explanation && primaryScore.explanation.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-bold text-navy">
                    Requirement Verification & Evidence
                  </h2>
                  <p className="text-xs text-slate-500">
                    Every matched requirement is verified with exact snippets from the CV. Click any snippet to highlight in raw text.
                  </p>
                </div>
              </div>

              <div className="space-y-2.5">
                {primaryScore.explanation.map((req, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 hover:bg-slate-50 transition-colors space-y-1.5"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {req.status === "matched" && (
                          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
                        )}
                        {req.status === "partial" && (
                          <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
                        )}
                        {req.status === "missing" && (
                          <XCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
                        )}
                        <span className="text-xs font-semibold text-navy">
                          {req.requirement}
                        </span>
                      </div>
                      <span
                        className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded ${
                          req.status === "matched"
                            ? "bg-emerald-100 text-emerald-800"
                            : req.status === "partial"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-rose-100 text-rose-800"
                        }`}
                      >
                        {req.status}
                      </span>
                    </div>

                    {req.evidence_snippet ? (
                      <div
                        onClick={() => setActiveHighlight(req.evidence_snippet || "")}
                        className="cursor-pointer bg-white p-2 rounded border border-slate-200 hover:border-teal text-xs text-slate-700 italic font-mono transition-colors group"
                        title="Click to locate snippet in raw CV text"
                      >
                        <div className="flex items-center justify-between text-[10px] text-slate-400 not-italic font-sans mb-0.5">
                          <span>Evidence ({req.source_field || "CV snippet"}):</span>
                          <span className="text-teal group-hover:underline font-medium">Highlight in CV</span>
                        </div>
                        "{req.evidence_snippet}"
                      </div>
                    ) : (
                      <div className="text-[11px] text-slate-400 italic">
                        No verified evidence found in candidate CV.
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Card 3: Structured Profile (with HR Correction ability) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-navy flex items-center gap-2">
                  <Briefcase className="w-4 h-4 text-teal" />
                  Structured Profile
                </h2>
                <p className="text-xs text-slate-500">
                  Extracted and normalized profile. HR can edit and save corrections.
                </p>
              </div>

              {!isEditingProfile ? (
                <button
                  type="button"
                  onClick={() => setIsEditingProfile(true)}
                  className="px-3 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition-colors"
                >
                  Edit Profile
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setIsEditingProfile(false);
                      setEditedSkills(candidate.profile?.skills || []);
                    }}
                    className="px-2.5 py-1 text-xs text-slate-500 hover:text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveProfile}
                    disabled={updateProfileMutation.isPending}
                    className="px-3 py-1.5 bg-teal hover:bg-teal-dark text-white rounded-lg text-xs font-semibold flex items-center gap-1 transition-colors"
                  >
                    <Save className="w-3.5 h-3.5" />
                    Save HR Corrections
                  </button>
                </div>
              )}
            </div>

            {profileSaveSuccess && (
              <div className="p-2.5 bg-teal/10 border border-teal/20 text-teal-dark text-xs font-medium rounded-lg flex items-center gap-2">
                <Check className="w-4 h-4 text-teal" />
                <span>Profile updated and marked verified by HR!</span>
              </div>
            )}

            {/* Experience Section */}
            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs font-bold text-slate-700 uppercase tracking-wider">
                <span className="flex items-center gap-1.5">
                  <Briefcase className="w-3.5 h-3.5 text-slate-400" />
                  Work Experience
                </span>
                <span className="font-mono text-teal-dark">
                  Total: {candidate.profile?.total_relevant_months || 0} months (
                  {((candidate.profile?.total_relevant_months || 0) / 12).toFixed(1)} yrs)
                </span>
              </div>

              <div className="space-y-2">
                {candidate.profile?.experience?.map((exp, idx) => (
                  <div key={idx} className="p-3 rounded-lg border border-slate-100 bg-slate-50 text-xs space-y-1">
                    <div className="flex items-center justify-between font-semibold text-navy">
                      <span>{exp.title || "Untitled Role"}</span>
                      <span className="text-slate-500 font-mono text-[11px]">
                        {exp.start} — {exp.end} ({exp.months} mos)
                      </span>
                    </div>
                    <div className="text-slate-600 font-medium">{exp.employer}</div>
                    {exp.responsibilities_text && (
                      <p className="text-slate-500 text-[11px] leading-relaxed pt-1">
                        {exp.responsibilities_text}
                      </p>
                    )}
                  </div>
                ))}
                {(!candidate.profile?.experience || candidate.profile.experience.length === 0) && (
                  <div className="text-xs text-slate-400 italic">No experience entries parsed.</div>
                )}
              </div>
            </div>

            {/* Education Section */}
            <div className="border-t border-slate-100 pt-4 space-y-3">
              <div className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                <GraduationCap className="w-3.5 h-3.5 text-slate-400" />
                Education
              </div>
              <div className="space-y-2">
                {candidate.profile?.education?.map((edu, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg border border-slate-100 bg-slate-50 text-xs">
                    <div className="font-semibold text-navy">{edu.degree || "Degree"} in {edu.field || "Field"}</div>
                    <div className="text-slate-500 text-[11px] flex justify-between">
                      <span>{edu.institution || "Institution"}</span>
                      <span className="font-mono">{edu.start_year || "?"} — {edu.end_year || "Present"}</span>
                    </div>
                  </div>
                ))}
                {(!candidate.profile?.education || candidate.profile.education.length === 0) && (
                  <div className="text-xs text-slate-400 italic">No education entries parsed.</div>
                )}
              </div>
            </div>

            {/* Skills Section */}
            <div className="border-t border-slate-100 pt-4 space-y-2">
              <div className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                Normalized Skills ({editedSkills.length})
              </div>

              <div className="flex flex-wrap gap-1.5">
                {editedSkills.map((sk, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-100 text-slate-800 text-xs font-medium"
                  >
                    <span>{sk}</span>
                    {isEditingProfile && (
                      <button
                        type="button"
                        onClick={() => handleRemoveSkill(sk)}
                        className="text-slate-400 hover:text-rose-600"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    )}
                  </span>
                ))}
              </div>

              {isEditingProfile && (
                <div className="flex gap-2 pt-2">
                  <input
                    type="text"
                    value={newSkillInput}
                    onChange={(e) => setNewSkillInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handleAddSkill();
                      }
                    }}
                    placeholder="Add verified skill..."
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs flex-1 focus:outline-none focus:ring-1 focus:ring-teal"
                  />
                  <button
                    type="button"
                    onClick={handleAddSkill}
                    className="px-3 py-1.5 bg-slate-700 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold flex items-center gap-1"
                  >
                    <Plus className="w-3 h-3" />
                    Add
                  </button>
                </div>
              )}
            </div>

            {/* Languages Section */}
            {candidate.profile?.languages && candidate.profile.languages.length > 0 && (
              <div className="border-t border-slate-100 pt-4 space-y-2">
                <div className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                  <Languages className="w-3.5 h-3.5 text-slate-400" />
                  Languages
                </div>
                <div className="flex flex-wrap gap-2">
                  {candidate.profile.languages.map((l, idx) => (
                    <span key={idx} className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-medium">
                      {l.name} {l.level ? `(${l.level})` : ""}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Card 4: HR Recruitment Decision */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <h2 className="text-sm font-bold text-navy flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-teal" />
              Recruitment Decision (HR Action)
            </h2>
            <p className="text-xs text-slate-500">
              Assign recruitment status and record recruitment rationale. The system strictly avoids automatic rejection.
            </p>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => decisionMutation.mutate("shortlisted")}
                disabled={decisionMutation.isPending}
                className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  decisionStatus === "shortlisted"
                    ? "bg-emerald-600 text-white shadow-sm ring-2 ring-emerald-300"
                    : "bg-emerald-50 text-emerald-800 hover:bg-emerald-100 border border-emerald-200"
                }`}
              >
                <CheckCircle2 className="w-4 h-4" />
                Shortlist Candidate
              </button>

              <button
                type="button"
                onClick={() => decisionMutation.mutate("interview")}
                disabled={decisionMutation.isPending}
                className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  decisionStatus === "interview"
                    ? "bg-sky-600 text-white shadow-sm ring-2 ring-sky-300"
                    : "bg-sky-50 text-sky-800 hover:bg-sky-100 border border-sky-200"
                }`}
              >
                <Clock className="w-4 h-4" />
                Invite to Interview
              </button>

              <button
                type="button"
                onClick={() => decisionMutation.mutate("not_shortlisted")}
                disabled={decisionMutation.isPending}
                className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  decisionStatus === "not_shortlisted"
                    ? "bg-slate-700 text-white shadow-sm ring-2 ring-slate-400"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200"
                }`}
              >
                <UserX className="w-4 h-4" />
                Not Shortlisted
              </button>
            </div>

            {/* Decision Notes */}
            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Recruitment Notes / Rationale
              </label>
              <textarea
                rows={3}
                value={decisionNote}
                onChange={(e) => setDecisionNote(e.target.value)}
                placeholder="Document reasons, interview schedules, or feedback for audit trail..."
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-navy"
              />
            </div>

            <div className="flex items-center justify-between">
              {decisionSuccess ? (
                <span className="text-xs font-semibold text-emerald-600 flex items-center gap-1">
                  <Check className="w-4 h-4" /> Decision logged successfully!
                </span>
              ) : (
                <span />
              )}

              <button
                type="button"
                onClick={() =>
                  decisionMutation.mutate(
                    (decisionStatus as "shortlisted" | "interview" | "not_shortlisted") || "new"
                  )
                }
                disabled={decisionMutation.isPending}
                className="px-4 py-1.5 bg-teal hover:bg-teal-dark text-white rounded-lg text-xs font-semibold transition-colors disabled:opacity-50"
              >
                Save Decision & Notes
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
