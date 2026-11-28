import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Briefcase,
  Plus,
  Users,
  EyeOff,
  Eye,
  Calendar,
  Trash2,
  Edit,
  ArrowRight,
  ShieldCheck,
  AlertCircle,
  Clock,
  Sparkles,
} from "lucide-react";
import { apiGetJobs, apiDeleteJob } from "../api";
import { Job } from "../api/types";

export const JobsPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [deleteConfirmId, setDeleteConfirmId] = useState<number | null>(null);

  const {
    data: jobs = [],
    isLoading,
    isError,
    error,
  } = useQuery<Job[]>({
    queryKey: ["jobs"],
    queryFn: apiGetJobs,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => apiDeleteJob(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setDeleteConfirmId(null);
    },
  });

  const handleDelete = (id: number) => {
    deleteMutation.mutate(id);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold text-navy flex items-center gap-2">
            <Briefcase className="w-7 h-7 text-teal" />
            Recruitment Jobs
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage open positions, configure screening criteria, and evaluate candidate pools with explainable AI.
          </p>
        </div>

        <Link
          to="/jobs/new"
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-teal hover:bg-teal-dark text-white font-medium shadow-sm transition-colors text-sm"
        >
          <Plus className="w-4 h-4" />
          Create New Job
        </Link>
      </div>

      {/* Loading & Error States */}
      {isLoading && (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mr-3"></div>
          <span>Loading jobs...</span>
        </div>
      )}

      {isError && (
        <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <p className="text-sm">
            Failed to load jobs: {error instanceof Error ? error.message : "Unknown error"}
          </p>
        </div>
      )}

      {/* Empty State */}
      {!isLoading && !isError && jobs.length === 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center max-w-lg mx-auto shadow-sm">
          <div className="w-14 h-14 bg-teal/10 text-teal rounded-full flex items-center justify-center mx-auto mb-4">
            <Briefcase className="w-7 h-7" />
          </div>
          <h2 className="text-lg font-semibold text-navy">No jobs created yet</h2>
          <p className="text-sm text-slate-500 mt-2 mb-6">
            Get started by creating your first job opening. You can define required skills, experience, and weights, or paste a description to auto-extract criteria.
          </p>
          <Link
            to="/jobs/new"
            className="inline-flex items-center gap-2 px-4 py-2 bg-teal hover:bg-teal-dark text-white rounded-lg font-medium text-sm transition-colors"
          >
            <Plus className="w-4 h-4" />
            Create First Job
          </Link>
        </div>
      )}

      {/* Jobs Grid / Cards */}
      {!isLoading && !isError && jobs.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {jobs.map((job) => (
            <div
              key={job.id}
              className="bg-white rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between overflow-hidden"
            >
              <div className="p-5">
                {/* Header: Title and Blind Mode */}
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h2 className="font-semibold text-navy text-lg leading-tight hover:text-teal transition-colors">
                    <Link to={`/jobs/${job.id}`}>{job.title}</Link>
                  </h2>
                  {job.blind_mode ? (
                    <span
                      title="Blind mode enabled: candidate personal details are masked during initial screening"
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200 flex-shrink-0"
                    >
                      <EyeOff className="w-3.5 h-3.5" />
                      Blind
                    </span>
                  ) : (
                    <span
                      title="Standard mode: candidate names visible"
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200 flex-shrink-0"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      Standard
                    </span>
                  )}
                </div>

                {/* Description snippet */}
                <p className="text-xs text-slate-600 line-clamp-2 mb-4 leading-relaxed">
                  {job.description || "No description provided."}
                </p>

                {/* Key specs */}
                <div className="grid grid-cols-2 gap-2 py-2 border-y border-slate-100 text-xs text-slate-600 mb-3">
                  <div className="flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-slate-400" />
                    <span>{job.required_years > 0 ? `${job.required_years}+ yrs exp` : "Any exp"}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <ShieldCheck className="w-3.5 h-3.5 text-slate-400" />
                    <span className="capitalize">{job.education_level || "Any"} degree</span>
                  </div>
                </div>

                {/* Must-have skills pills */}
                <div className="mb-3">
                  <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
                    Must-Have Skills ({job.must_have_skills?.length || 0})
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {job.must_have_skills?.slice(0, 4).map((skill, idx) => (
                      <span
                        key={idx}
                        className="inline-block px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-medium"
                      >
                        {skill.name}
                      </span>
                    ))}
                    {(job.must_have_skills?.length || 0) > 4 && (
                      <span className="text-xs text-slate-400 font-medium self-center">
                        +{(job.must_have_skills?.length || 0) - 4} more
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Card Footer */}
              <div className="bg-slate-50 px-5 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500">
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-1 font-medium text-slate-700">
                    <Users className="w-3.5 h-3.5 text-teal" />
                    {job.candidate_count ?? 0} CVs
                  </span>
                  <span className="flex items-center gap-1 text-slate-400">
                    <Calendar className="w-3.5 h-3.5" />
                    {new Date(job.created_at).toLocaleDateString()}
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => navigate(`/jobs/${job.id}/edit`)}
                    className="p-1.5 text-slate-400 hover:text-slate-600 rounded hover:bg-slate-200 transition-colors"
                    title="Edit job requirements"
                  >
                    <Edit className="w-3.5 h-3.5" />
                  </button>

                  {deleteConfirmId === job.id ? (
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => handleDelete(job.id)}
                        disabled={deleteMutation.isPending}
                        className="px-2 py-1 bg-rose-600 hover:bg-rose-700 text-white rounded font-medium text-[11px]"
                      >
                        {deleteMutation.isPending ? "..." : "Confirm"}
                      </button>
                      <button
                        onClick={() => setDeleteConfirmId(null)}
                        className="px-1.5 py-1 text-slate-500 hover:text-slate-700 text-[11px]"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={() => setDeleteConfirmId(job.id)}
                      className="p-1.5 text-slate-400 hover:text-rose-600 rounded hover:bg-rose-50 transition-colors"
                      title="Delete job"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}

                  <Link
                    to={`/jobs/${job.id}`}
                    className="inline-flex items-center gap-1 px-2.5 py-1 bg-teal hover:bg-teal-dark text-white rounded font-medium transition-colors ml-1"
                  >
                    Open
                    <ArrowRight className="w-3 h-3" />
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
