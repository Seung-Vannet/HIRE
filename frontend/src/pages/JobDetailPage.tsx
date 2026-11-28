import React, { useState, useEffect, useRef } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Briefcase,
  ArrowLeft,
  Upload,
  ListOrdered,
  Sliders,
  EyeOff,
  Eye,
  FileText,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  RefreshCw,
  Search,
  Filter,
  ArrowRight,
  ShieldAlert,
  Edit,
  ExternalLink,
  ChevronRight,
  Sparkles,
  Info,
  Download,
  ArrowUpDown,
  RotateCcw,
} from "lucide-react";
import {
  apiGetJob,
  apiUploadFiles,
  apiGetJobProgress,
  apiGetRanking,
  apiRescoreJob,
  apiUpdateJob,
  apiRetryCandidate,
  apiExportJobUrl,
} from "../api";
import {
  Job,
  RankingResponse,
  UploadProgressResponse,
  RankedCandidateItem,
  JobWeights,
} from "../api/types";
import { StatusChip } from "../components/StatusChip";
import { ScoreBar } from "../components/ScoreBar";
import { KnockoutBadge } from "../components/KnockoutBadge";
import { WeightSliders } from "../components/WeightSliders";

type ActiveTab = "upload" | "ranked" | "settings";

export const JobDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const jobId = parseInt(id || "0", 10);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<ActiveTab>("ranked");
  const [selectedMethod, setSelectedMethod] = useState<"A" | "B" | "C" | "D">("C");
  const [blindOverride, setBlindOverride] = useState<boolean | null>(null);
  const [skillFilter, setSkillFilter] = useState<string>("");
  const [knockoutFilter, setKnockoutFilter] = useState<"all" | "passed" | "failed">("all");
  const [sortBy, setSortBy] = useState<"rank" | "score" | "confidence">("rank");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [retryingFileId, setRetryingFileId] = useState<number | null>(null);

  // Drag and drop upload state
  const [uploadFiles, setUploadFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadSuccessMsg, setUploadSuccessMsg] = useState<string | null>(null);
  const [uploadErrorMsg, setUploadErrorMsg] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Rescore state
  const [isRescoring, setIsRescoring] = useState(false);
  const [rescoreMsg, setRescoreMsg] = useState<string | null>(null);

  // Settings weights edit state
  const [settingsWeights, setSettingsWeights] = useState<JobWeights | null>(null);

  // 1. Fetch Job
  const {
    data: job,
    isLoading: isLoadingJob,
    isError: isJobError,
  } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => apiGetJob(jobId),
    enabled: !isNaN(jobId) && jobId > 0,
  });

  // Effective blind mode
  const effectiveBlindMode =
    blindOverride !== null ? blindOverride : (job?.blind_mode ?? true);

  // Init settings weights
  useEffect(() => {
    if (job?.weights && !settingsWeights) {
      setSettingsWeights(job.weights);
    }
  }, [job]);

  // 2. Fetch Progress (polling when on upload tab or when active files exist)
  const {
    data: progress,
    refetch: refetchProgress,
  } = useQuery<UploadProgressResponse>({
    queryKey: ["jobProgress", jobId],
    queryFn: () => apiGetJobProgress(jobId),
    enabled: !isNaN(jobId) && jobId > 0,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data || data.total_files === 0) return false;
      const counts = data.counts || {};
      const activeCount =
        (counts.queued || 0) +
        (counts.extracting || 0) +
        (counts.parsing || 0) +
        (counts.scoring || 0);
      return activeCount > 0 ? 2000 : false;
    },
  });

  // 3. Fetch Rankings
  const {
    data: rankingData,
    isLoading: isLoadingRanking,
    refetch: refetchRanking,
  } = useQuery<RankingResponse>({
    queryKey: ["ranking", jobId, selectedMethod, effectiveBlindMode],
    queryFn: () => apiGetRanking(jobId, selectedMethod, effectiveBlindMode),
    enabled: !isNaN(jobId) && jobId > 0 && activeTab === "ranked",
  });

  // Upload handler
  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const filesArray = Array.from(e.target.files);
      setUploadFiles((prev) => [...prev, ...filesArray]);
      setUploadSuccessMsg(null);
      setUploadErrorMsg(null);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files) {
      const filesArray = Array.from(e.dataTransfer.files);
      setUploadFiles((prev) => [...prev, ...filesArray]);
      setUploadSuccessMsg(null);
      setUploadErrorMsg(null);
    }
  };

  const handleUploadSubmit = async () => {
    if (uploadFiles.length === 0) return;
    setIsUploading(true);
    setUploadErrorMsg(null);
    setUploadSuccessMsg(null);

    try {
      const resp = await apiUploadFiles(jobId, uploadFiles);
      setUploadSuccessMsg(
        `Successfully uploaded ${resp.candidate_ids.length} CV(s)! Processing started.`
      );
      setUploadFiles([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
      queryClient.invalidateQueries({ queryKey: ["jobProgress", jobId] });
      queryClient.invalidateQueries({ queryKey: ["ranking", jobId] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      refetchProgress();
    } catch (err) {
      setUploadErrorMsg(err instanceof Error ? err.message : "Failed to upload files.");
    } finally {
      setIsUploading(false);
    }
  };

  // Rescore handler
  const handleRescore = async () => {
    setIsRescoring(true);
    setRescoreMsg(null);
    try {
      // First save weights if updated
      if (settingsWeights) {
        await apiUpdateJob(jobId, { weights: settingsWeights });
      }
      const res = await apiRescoreJob(jobId, [selectedMethod], effectiveBlindMode);
      setRescoreMsg(`Rescored ${res.scores_updated} candidate(s) successfully!`);
      queryClient.invalidateQueries({ queryKey: ["ranking", jobId] });
      queryClient.invalidateQueries({ queryKey: ["job", jobId] });
      refetchRanking();
    } catch (err) {
      setRescoreMsg(`Rescore failed: ${err instanceof Error ? err.message : "Unknown error"}`);
    } finally {
      setIsRescoring(false);
    }
  };

  // Filtered rankings
  const filteredRankings = (rankingData?.rankings || []).filter((cand) => {
    // Knockout filter
    if (knockoutFilter === "passed" && !cand.knockout.passed) return false;
    if (knockoutFilter === "failed" && cand.knockout.passed) return false;

    // Skill filter
    if (skillFilter.trim()) {
      const query = skillFilter.toLowerCase();
      const hasSkill = cand.matched_skills.some((s) => s.toLowerCase().includes(query));
      if (!hasSkill) return false;
    }
    return true;
  });

  // Sorted rankings
  const sortedRankings = React.useMemo(() => {
    return [...filteredRankings].sort((a, b) => {
      let diff = 0;
      if (sortBy === "rank") diff = a.rank - b.rank;
      else if (sortBy === "score") diff = a.total_score - b.total_score;
      else if (sortBy === "confidence") diff = a.parse_confidence - b.parse_confidence;
      return sortOrder === "asc" ? diff : -diff;
    });
  }, [filteredRankings, sortBy, sortOrder]);

  // Retry candidate handler
  const handleRetryCandidate = async (candidateId: number) => {
    setRetryingFileId(candidateId);
    try {
      await apiRetryCandidate(candidateId);
      queryClient.invalidateQueries({ queryKey: ["jobProgress", jobId] });
      refetchProgress();
    } catch (e) {
      alert("Failed to retry file: " + (e instanceof Error ? e.message : "Error"));
    } finally {
      setRetryingFileId(null);
    }
  };

  if (isLoadingJob) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mr-3"></div>
        <span>Loading job position...</span>
      </div>
    );
  }

  if (isJobError || !job) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 space-y-3">
        <h2 className="text-lg font-bold">Job Not Found</h2>
        <p className="text-sm">Could not retrieve job #{jobId}. It may have been deleted.</p>
        <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm font-semibold text-rose-800 underline">
          <ArrowLeft className="w-4 h-4" /> Back to Jobs
        </Link>
      </div>
    );
  }

  // Calculate progress percent
  const totalFiles = progress?.total_files || 0;
  const counts = progress?.counts || {};
  const completedFiles =
    (counts.done || 0) + (counts.needs_review || 0) + (counts.failed || 0);
  const progressPercent = totalFiles > 0 ? Math.round((completedFiles / totalFiles) * 100) : 0;
  const isActivelyProcessing =
    ((counts.queued || 0) +
      (counts.extracting || 0) +
      (counts.parsing || 0) +
      (counts.scoring || 0)) > 0;

  return (
    <div className="space-y-6 pb-12">
      {/* Top Breadcrumb & Job Header */}
      <div className="space-y-2">
        <Link
          to="/jobs"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-navy transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Recruitment Jobs
        </Link>

        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-slate-200">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold text-navy">{job.title}</h1>
              <button
                onClick={() => navigate(`/jobs/${job.id}/edit`)}
                className="p-1.5 text-slate-400 hover:text-slate-700 rounded hover:bg-slate-100 transition-colors"
                title="Edit Job Requirements"
              >
                <Edit className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-500 mt-1 line-clamp-1 max-w-2xl">
              {job.description || "No description."}
            </p>
          </div>

          <div className="flex items-center gap-3">
            {/* Blind Mode Toggle */}
            <div
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-semibold cursor-pointer transition-colors ${
                effectiveBlindMode
                  ? "bg-indigo-50 border-indigo-200 text-indigo-800"
                  : "bg-white border-slate-200 text-slate-700 shadow-sm"
              }`}
              onClick={() => setBlindOverride(!effectiveBlindMode)}
              title="Toggle Blind Screening Mode: hides candidate name, email, phone, location"
            >
              {effectiveBlindMode ? (
                <>
                  <EyeOff className="w-4 h-4 text-indigo-600" />
                  <span>Blind Mode: Active</span>
                </>
              ) : (
                <>
                  <Eye className="w-4 h-4 text-slate-500" />
                  <span>Blind Mode: Off (Names Visible)</span>
                </>
              )}
            </div>

            <div className="px-3 py-1.5 rounded-lg bg-teal/10 border border-teal/20 text-teal-dark text-xs font-semibold">
              {progress?.total_files ?? job.candidate_count ?? 0} CVs
            </div>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex items-center gap-2 border-b border-slate-200 text-sm">
        <button
          onClick={() => setActiveTab("ranked")}
          className={`pb-3 px-4 font-semibold flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === "ranked"
              ? "border-teal text-teal"
              : "border-transparent text-slate-500 hover:text-navy"
          }`}
        >
          <ListOrdered className="w-4 h-4" />
          Ranked Candidates
        </button>

        <button
          onClick={() => setActiveTab("upload")}
          className={`pb-3 px-4 font-semibold flex items-center gap-2 border-b-2 transition-colors relative ${
            activeTab === "upload"
              ? "border-teal text-teal"
              : "border-transparent text-slate-500 hover:text-navy"
          }`}
        >
          <Upload className="w-4 h-4" />
          Upload & Processing
          {isActivelyProcessing && (
            <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
          )}
        </button>

        <button
          onClick={() => setActiveTab("settings")}
          className={`pb-3 px-4 font-semibold flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === "settings"
              ? "border-teal text-teal"
              : "border-transparent text-slate-500 hover:text-navy"
          }`}
        >
          <Sliders className="w-4 h-4" />
          Weights & Rescoring
        </button>
      </div>

      {/* ================= TAB 1: UPLOAD & PROCESSING ================= */}
      {activeTab === "upload" && (
        <div className="space-y-6">
          {/* Upload Drop Zone */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h2 className="text-base font-semibold text-navy">Bulk CV Upload</h2>
            <p className="text-xs text-slate-500">
              Upload multiple candidate CVs in PDF, DOCX, or a ZIP archive containing them. English CVs only. Max 10MB per file, max 300 files.
            </p>

            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-slate-300 hover:border-teal rounded-xl p-8 text-center cursor-pointer transition-colors bg-slate-50 hover:bg-teal/5 flex flex-col items-center justify-center space-y-2"
            >
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.docx,.zip,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/zip"
                onChange={handleFileSelect}
                className="hidden"
              />
              <div className="w-12 h-12 rounded-full bg-teal/10 text-teal flex items-center justify-center mb-1">
                <Upload className="w-6 h-6" />
              </div>
              <p className="text-sm font-semibold text-navy">
                Click to browse or drag & drop CV files here
              </p>
              <p className="text-xs text-slate-400">
                Supports PDF, DOCX, or ZIP (up to 300 files)
              </p>
            </div>

            {/* Selected files preview */}
            {uploadFiles.length > 0 && (
              <div className="space-y-3 pt-2">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                  <span>Selected files ({uploadFiles.length}):</span>
                  <button
                    type="button"
                    onClick={() => setUploadFiles([])}
                    className="text-rose-600 hover:underline"
                  >
                    Clear selection
                  </button>
                </div>

                <div className="max-h-40 overflow-y-auto space-y-1.5 p-2 bg-slate-50 rounded-lg border border-slate-200 text-xs">
                  {uploadFiles.map((f, i) => (
                    <div key={i} className="flex items-center justify-between text-slate-600">
                      <span className="truncate max-w-md">{f.name}</span>
                      <span className="text-slate-400 font-mono">
                        {(f.size / (1024 * 1024)).toFixed(2)} MB
                      </span>
                    </div>
                  ))}
                </div>

                <div className="flex justify-end pt-2">
                  <button
                    onClick={handleUploadSubmit}
                    disabled={isUploading}
                    className="px-5 py-2.5 bg-teal hover:bg-teal-dark text-white rounded-lg font-semibold text-sm shadow-sm transition-colors disabled:opacity-50 flex items-center gap-2"
                  >
                    {isUploading ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                        Uploading & Enqueuing...
                      </>
                    ) : (
                      <>
                        <Upload className="w-4 h-4" />
                        Start Ingestion ({uploadFiles.length} files)
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}

            {/* Alerts */}
            {uploadSuccessMsg && (
              <div className="p-3.5 rounded-lg bg-teal/10 border border-teal/20 text-teal-dark text-xs font-medium flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal flex-shrink-0" />
                <span>{uploadSuccessMsg}</span>
              </div>
            )}

            {uploadErrorMsg && (
              <div className="p-3.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0" />
                <span>{uploadErrorMsg}</span>
              </div>
            )}
          </div>

          {/* Processing Progress Monitor */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-navy flex items-center gap-2">
                  Processing Queue & Status
                  {isActivelyProcessing && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
                      <RefreshCw className="w-3 h-3 animate-spin" />
                      Live Processing
                    </span>
                  )}
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Extracted text $\rightarrow$ LLM parsing $\rightarrow$ Skill normalization $\rightarrow$ Deduplication $\rightarrow$ Scoring.
                </p>
              </div>

              <button
                onClick={() => refetchProgress()}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-600 transition-colors self-start"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Refresh Status
              </button>
            </div>

            {/* Progress Bar & Counters */}
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-600">
                <span>Overall Progress ({completedFiles}/{totalFiles} processed)</span>
                <span className="font-mono text-navy">{progressPercent}%</span>
              </div>
              <div className="w-full bg-slate-200 h-2.5 rounded-full overflow-hidden">
                <div
                  className="h-full bg-teal transition-all duration-500 rounded-full"
                  style={{ width: `${progressPercent}%` }}
                />
              </div>

              {/* Status Counters Chips */}
              <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-2 pt-2 text-center text-xs">
                <div className="p-2 rounded bg-slate-50 border border-slate-200">
                  <div className="text-slate-400 font-medium text-[10px] uppercase">Queued</div>
                  <div className="text-base font-bold text-slate-700">{counts.queued || 0}</div>
                </div>
                <div className="p-2 rounded bg-sky-50 border border-sky-200">
                  <div className="text-sky-600 font-medium text-[10px] uppercase">Extracting</div>
                  <div className="text-base font-bold text-sky-800">{counts.extracting || 0}</div>
                </div>
                <div className="p-2 rounded bg-indigo-50 border border-indigo-200">
                  <div className="text-indigo-600 font-medium text-[10px] uppercase">Parsing</div>
                  <div className="text-base font-bold text-indigo-800">{counts.parsing || 0}</div>
                </div>
                <div className="p-2 rounded bg-purple-50 border border-purple-200">
                  <div className="text-purple-600 font-medium text-[10px] uppercase">Scoring</div>
                  <div className="text-base font-bold text-purple-800">{counts.scoring || 0}</div>
                </div>
                <div className="p-2 rounded bg-emerald-50 border border-emerald-200">
                  <div className="text-emerald-600 font-medium text-[10px] uppercase">Done</div>
                  <div className="text-base font-bold text-emerald-800">{counts.done || 0}</div>
                </div>
                <div className="p-2 rounded bg-amber-50 border border-amber-200">
                  <div className="text-amber-600 font-medium text-[10px] uppercase">Review Req</div>
                  <div className="text-base font-bold text-amber-800">{counts.needs_review || 0}</div>
                </div>
                <div className="p-2 rounded bg-rose-50 border border-rose-200">
                  <div className="text-rose-600 font-medium text-[10px] uppercase">Failed</div>
                  <div className="text-base font-bold text-rose-800">{counts.failed || 0}</div>
                </div>
              </div>
            </div>

            {/* Per-File Progress Table */}
            <div className="overflow-x-auto border border-slate-200 rounded-lg">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
                  <tr>
                    <th className="py-2.5 px-3">#</th>
                    <th className="py-2.5 px-3">Filename</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3">Parse Confidence</th>
                    <th className="py-2.5 px-3">Duplicate / Notes</th>
                    <th className="py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-normal">
                  {(!progress?.files || progress.files.length === 0) ? (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-slate-400 italic">
                        No files uploaded for this position yet.
                      </td>
                    </tr>
                  ) : (
                    progress.files.map((file) => (
                      <tr key={file.id} className="hover:bg-slate-50/70 transition-colors">
                        <td className="py-2 px-3 font-mono text-slate-400">#{file.id}</td>
                        <td className="py-2 px-3 font-medium text-navy max-w-xs truncate">
                          {file.filename}
                        </td>
                        <td className="py-2 px-3">
                          <StatusChip status={file.status} />
                        </td>
                        <td className="py-2 px-3">
                          <span
                            className={`font-mono font-medium ${
                              file.parse_confidence >= 0.7
                                ? "text-emerald-700"
                                : file.parse_confidence >= 0.5
                                ? "text-amber-700"
                                : "text-rose-600 font-bold"
                            }`}
                          >
                            {(file.parse_confidence * 100).toFixed(0)}%
                          </span>
                          {file.parse_confidence < 0.6 && file.status !== "queued" && (
                            <span className="ml-1.5 text-[10px] px-1.5 py-0.2 rounded bg-amber-100 text-amber-800 font-semibold">
                              verify
                            </span>
                          )}
                        </td>
                        <td className="py-2 px-3 text-slate-500">
                          {file.duplicate_of ? (
                            <span className="inline-flex items-center gap-1 text-[11px] text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                              Duplicate of #{file.duplicate_of}
                            </span>
                          ) : file.error_message ? (
                            <span className="text-rose-600 text-[11px] line-clamp-1" title={file.error_message}>
                              {file.error_message}
                            </span>
                          ) : (
                            <span className="text-slate-400">—</span>
                          )}
                        </td>
                        <td className="py-2 px-3 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            {(file.status === "failed" || file.status === "needs_review") && (
                              <button
                                onClick={() => handleRetryCandidate(file.id)}
                                disabled={retryingFileId === file.id}
                                className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 hover:text-amber-900 bg-amber-50 hover:bg-amber-100 px-2 py-0.5 rounded border border-amber-200 transition-colors"
                                title="Retry pipeline processing for this file"
                              >
                                <RotateCcw className={`w-3 h-3 ${retryingFileId === file.id ? "animate-spin" : ""}`} />
                                Retry
                              </button>
                            )}
                            <Link
                              to={`/candidates/${file.id}`}
                              className="inline-flex items-center gap-1 text-teal hover:text-teal-dark font-semibold text-xs ml-1"
                            >
                              View
                              <ArrowRight className="w-3 h-3" />
                            </Link>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ================= TAB 2: RANKED LIST ================= */}
      {activeTab === "ranked" && (
        <div className="space-y-5">
          {/* Controls Bar: Method Selector, Filters, Search */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm space-y-3">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              {/* Method Selector Tabs */}
              <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg">
                <button
                  onClick={() => setSelectedMethod("C")}
                  className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                    selectedMethod === "C"
                      ? "bg-white text-navy shadow-sm"
                      : "text-slate-600 hover:text-navy"
                  }`}
                >
                  Method C (Hybrid) ★
                </button>
                <button
                  onClick={() => setSelectedMethod("B")}
                  className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                    selectedMethod === "B"
                      ? "bg-white text-navy shadow-sm"
                      : "text-slate-600 hover:text-navy"
                  }`}
                >
                  Method B (Embeddings)
                </button>
                <button
                  onClick={() => setSelectedMethod("A")}
                  className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                    selectedMethod === "A"
                      ? "bg-white text-navy shadow-sm"
                      : "text-slate-600 hover:text-navy"
                  }`}
                >
                  Method A (TF-IDF)
                </button>
                <button
                  onClick={() => setSelectedMethod("D")}
                  className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                    selectedMethod === "D"
                      ? "bg-white text-navy shadow-sm"
                      : "text-slate-600 hover:text-navy"
                  }`}
                >
                  Method D (LLM Judge)
                </button>
              </div>

              {/* Filters: Skill & Knockout */}
              <div className="flex flex-wrap items-center gap-2">
                {/* Skill search */}
                <div className="relative">
                  <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
                  <input
                    type="text"
                    placeholder="Filter by skill..."
                    value={skillFilter}
                    onChange={(e) => setSkillFilter(e.target.value)}
                    className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-navy"
                  />
                </div>

                {/* Knockout filter */}
                <select
                  value={knockoutFilter}
                  onChange={(e) => setKnockoutFilter(e.target.value as any)}
                  className="px-2.5 py-1.5 rounded-lg border border-slate-200 text-xs text-navy bg-white focus:outline-none"
                >
                  <option value="all">All Knockout Status</option>
                  <option value="passed">Knockout Passed Only</option>
                  <option value="failed">Knockout Failed Only</option>
                </select>

                {/* Sort control */}
                <div className="flex items-center gap-1">
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value as any)}
                    className="px-2 py-1.5 rounded-lg border border-slate-200 text-xs text-navy bg-white focus:outline-none"
                  >
                    <option value="rank">Sort by Rank</option>
                    <option value="score">Sort by Score</option>
                    <option value="confidence">Sort by Confidence</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => setSortOrder(sortOrder === "asc" ? "desc" : "asc")}
                    className="p-1.5 rounded-lg border border-slate-200 text-xs text-slate-600 hover:bg-slate-50 transition-colors"
                    title={`Direction: ${sortOrder.toUpperCase()}`}
                  >
                    <ArrowUpDown className="w-3.5 h-3.5" />
                  </button>
                </div>

                {/* Export Buttons */}
                <div className="flex items-center gap-1.5">
                  <a
                    href={apiExportJobUrl(jobId, selectedMethod, "csv")}
                    download={`job_${jobId}_shortlist_${selectedMethod}.csv`}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-sm transition-colors"
                    title="Export ranked candidates and shortlist to CSV"
                  >
                    <Download className="w-3.5 h-3.5 text-teal" />
                    CSV
                  </a>
                  <a
                    href={apiExportJobUrl(jobId, selectedMethod, "xlsx")}
                    download={`job_${jobId}_shortlist_${selectedMethod}.xlsx`}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-sm transition-colors"
                    title="Export ranked candidates and shortlist to Excel (.xlsx)"
                  >
                    <Download className="w-3.5 h-3.5 text-emerald-600" />
                    Excel (.xlsx)
                  </a>
                </div>

                <button
                  onClick={() => refetchRanking()}
                  className="p-1.5 text-slate-500 hover:text-navy rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors"
                  title="Refresh Rankings"
                >
                  <RefreshCw className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Method Explanation Hint */}
            <div className="text-[11px] text-slate-500 bg-slate-50 p-2.5 rounded-lg border border-slate-200 flex items-start gap-2">
              <Info className="w-4 h-4 text-teal flex-shrink-0 mt-0.5" />
              <div>
                {selectedMethod === "C" && (
                  <span>
                    <strong>Method C (Hybrid Primary):</strong> Combines deterministic knockout checks (must-have skills, degree, language), semantic role-relevance experience weighting, and verified skill coverage. Candidates with failed knockouts remain visible and ranked below passers.
                  </span>
                )}
                {selectedMethod === "B" && (
                  <span>
                    <strong>Method B (Semantic Embeddings):</strong> Local MiniLM sentence embeddings matching candidate profile vectors against job requirements and per-skill semantic thresholds ($\ge 0.70$).
                  </span>
                )}
                {selectedMethod === "A" && (
                  <span>
                    <strong>Method A (TF-IDF Baseline):</strong> Classical keyword cosine similarity baseline between job posting text and extracted CV text.
                  </span>
                )}
                {selectedMethod === "D" && (
                  <span>
                    <strong>Method D (LLM Judge):</strong> Strict rubric-based evaluation via language model returning subscores and rationale.
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Stats Bar */}
          {rankingData && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold text-slate-400 uppercase">Total Candidates</div>
                  <div className="text-xl font-bold text-navy">{rankingData.total_candidates}</div>
                </div>
                <div className="w-9 h-9 rounded-full bg-teal/10 text-teal flex items-center justify-center font-bold">
                  {rankingData.total_candidates}
                </div>
              </div>

              <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold text-slate-400 uppercase">Knockout Passed</div>
                  <div className="text-xl font-bold text-emerald-700">{rankingData.knockout_pass_count}</div>
                </div>
                <div className="w-9 h-9 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center">
                  <CheckCircle2 className="w-5 h-5" />
                </div>
              </div>

              <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold text-slate-400 uppercase">Knockout Flagged</div>
                  <div className="text-xl font-bold text-rose-700">{rankingData.knockout_fail_count}</div>
                </div>
                <div className="w-9 h-9 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center">
                  <XCircle className="w-5 h-5" />
                </div>
              </div>
            </div>
          )}

          {/* Ranked Candidates Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-navy text-sm">
                  Screening Leaderboard (Ranked by Method {selectedMethod})
                </h3>
                <p className="text-xs text-slate-500">
                  Scores are decision support. HR makes all final recruitment decisions.
                </p>
              </div>
              <span className="text-xs font-medium text-slate-500">
                Showing {filteredRankings.length} of {rankingData?.rankings?.length || 0} candidates
              </span>
            </div>

            {isLoadingRanking ? (
              <div className="py-20 text-center text-slate-500">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mx-auto mb-2"></div>
                <span className="text-xs">Computing explainable ranking...</span>
              </div>
            ) : filteredRankings.length === 0 ? (
              <div className="py-16 text-center text-slate-400 space-y-2">
                <p className="text-sm">No candidates match current criteria or none have been scored yet.</p>
                <button
                  onClick={() => setActiveTab("upload")}
                  className="text-xs font-semibold text-teal hover:underline"
                >
                  Upload CVs in the Upload tab $\rightarrow$
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
                    <tr>
                      <th className="py-3 px-3 w-12 text-center">Rank</th>
                      <th className="py-3 px-3">Candidate</th>
                      <th className="py-3 px-3 w-48">Total Score</th>
                      <th className="py-3 px-3">Matched Skills</th>
                      <th className="py-3 px-3">Missing Must-Haves</th>
                      <th className="py-3 px-3">Knockout</th>
                      <th className="py-3 px-3">Confidence</th>
                      <th className="py-3 px-3">Decision</th>
                      <th className="py-3 px-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-normal">
                    {sortedRankings.map((cand) => (
                      <tr
                        key={cand.candidate_id}
                        onClick={() => navigate(`/candidates/${cand.candidate_id}`)}
                        className="hover:bg-slate-50/80 cursor-pointer transition-colors"
                      >
                        {/* Rank */}
                        <td className="py-3 px-3 text-center font-bold text-slate-700">
                          #{cand.rank}
                        </td>

                        {/* Candidate Name / Label */}
                        <td className="py-3 px-3">
                          <div className="font-semibold text-navy flex items-center gap-1.5">
                            {cand.display_label}
                            {cand.duplicate_of && (
                              <span
                                title={`Duplicate of #${cand.duplicate_of}`}
                                className="px-1.5 py-0.2 rounded bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-medium"
                              >
                                dup
                              </span>
                            )}
                          </div>
                          <div className="text-[11px] text-slate-400 font-mono">
                            ID: #{cand.candidate_id}
                          </div>
                        </td>

                        {/* Total Score Bar */}
                        <td className="py-3 px-3">
                          <ScoreBar
                            score={cand.total_score}
                            subscores={cand.subscores}
                            showSubscores={true}
                          />
                        </td>

                        {/* Matched Skills */}
                        <td className="py-3 px-3 max-w-xs">
                          <div className="flex flex-wrap gap-1">
                            {cand.matched_skills.slice(0, 3).map((skill, idx) => (
                              <span
                                key={idx}
                                className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-800 text-[11px] font-medium border border-emerald-100"
                              >
                                {skill}
                              </span>
                            ))}
                            {cand.matched_skills.length > 3 && (
                              <span className="text-[10px] text-slate-400 font-semibold self-center">
                                +{cand.matched_skills.length - 3}
                              </span>
                            )}
                            {cand.matched_skills.length === 0 && (
                              <span className="text-slate-400 italic">None</span>
                            )}
                          </div>
                        </td>

                        {/* Missing Must-Haves */}
                        <td className="py-3 px-3 max-w-xs">
                          <div className="flex flex-wrap gap-1">
                            {cand.missing_must_haves.slice(0, 2).map((skill, idx) => (
                              <span
                                key={idx}
                                className="px-1.5 py-0.5 rounded bg-rose-50 text-rose-800 text-[11px] font-medium border border-rose-100"
                              >
                                {skill}
                              </span>
                            ))}
                            {cand.missing_must_haves.length > 2 && (
                              <span className="text-[10px] text-slate-400 font-semibold self-center">
                                +{cand.missing_must_haves.length - 2}
                              </span>
                            )}
                            {cand.missing_must_haves.length === 0 && (
                              <span className="text-emerald-600 font-medium text-[11px]">All met ✓</span>
                            )}
                          </div>
                        </td>

                        {/* Knockout Badge */}
                        <td className="py-3 px-3">
                          <KnockoutBadge knockout={cand.knockout} />
                        </td>

                        {/* Parse Confidence */}
                        <td className="py-3 px-3">
                          <span
                            className={`font-mono text-xs font-semibold ${
                              cand.parse_confidence < 0.6 ? "text-amber-700" : "text-slate-700"
                            }`}
                          >
                            {(cand.parse_confidence * 100).toFixed(0)}%
                          </span>
                          {cand.parse_confidence < 0.6 && (
                            <div className="text-[10px] text-amber-700 font-medium">Verify CV</div>
                          )}
                        </td>

                        {/* Decision */}
                        <td className="py-3 px-3">
                          <StatusChip status={cand.decision || "new"} />
                        </td>

                        {/* Action link */}
                        <td className="py-3 px-3 text-right">
                          <span className="inline-flex items-center gap-1 text-teal font-semibold text-xs group-hover:underline">
                            Inspect
                            <ChevronRight className="w-3.5 h-3.5" />
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ================= TAB 3: WEIGHTS & RESCORING ================= */}
      {activeTab === "settings" && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
            <div>
              <h2 className="text-base font-semibold text-navy flex items-center gap-2">
                <Sliders className="w-5 h-5 text-teal" />
                Screening Weights Configuration
              </h2>
              <p className="text-xs text-slate-500 mt-1">
                Customize how heavily each component influences the total score. When you change weights or criteria, click "Rescore Candidates" to recompute scores instantly without re-parsing CVs.
              </p>
            </div>

            {settingsWeights && (
              <WeightSliders weights={settingsWeights} onChange={setSettingsWeights} />
            )}

            {/* Rescore Trigger */}
            <div className="pt-4 border-t border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="text-xs text-slate-500">
                Rescoring recalculates subscores and total scores using Method {selectedMethod}.
              </div>

              <button
                onClick={handleRescore}
                disabled={isRescoring}
                className="px-5 py-2.5 bg-teal hover:bg-teal-dark text-white rounded-lg font-semibold text-xs shadow-sm transition-colors disabled:opacity-50 flex items-center gap-2 self-start"
              >
                {isRescoring ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    Rescoring Candidates...
                  </>
                ) : (
                  <>
                    <RefreshCw className="w-3.5 h-3.5" />
                    Save & Rescore Candidates
                  </>
                )}
              </button>
            </div>

            {rescoreMsg && (
              <div className="p-3.5 rounded-lg bg-teal/10 border border-teal/20 text-teal-dark text-xs font-medium flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal flex-shrink-0" />
                <span>{rescoreMsg}</span>
              </div>
            )}
          </div>

          {/* Thresholds Card */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
            <div>
              <h3 className="text-base font-semibold text-navy flex items-center gap-2">
                <Info className="w-4 h-4 text-teal" />
                Scoring Engine Thresholds & Model Parameters
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Configured system parameters used across classical and semantic scoring methods.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                  Semantic Skill Match Threshold
                </div>
                <div className="text-xl font-bold font-mono text-navy">0.70</div>
                <p className="text-[11px] text-slate-500 leading-normal">
                  Cosine similarity cutoff in Method B & C for semantic equivalence between CV skills and job requirements.
                </p>
              </div>

              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                  Role Relevance Threshold
                </div>
                <div className="text-xl font-bold font-mono text-navy">0.60</div>
                <p className="text-[11px] text-slate-500 leading-normal">
                  Embedding similarity required for a past role's title & duties to count towards required relevant months.
                </p>
              </div>

              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                  Parse Confidence Gate
                </div>
                <div className="text-xl font-bold font-mono text-navy">0.60</div>
                <p className="text-[11px] text-slate-500 leading-normal">
                  Threshold below which extracted profiles are marked 'Needs Review' with warning flags for manual verification.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
