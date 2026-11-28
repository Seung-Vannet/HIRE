import React from "react";
import { Loader2, CheckCircle2, AlertTriangle, XCircle, Clock } from "lucide-react";

interface StatusChipProps {
  status: string;
  errorMessage?: string | null;
}

export const StatusChip: React.FC<StatusChipProps> = ({ status, errorMessage }) => {
  switch (status) {
    case "done":
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
          <CheckCircle2 className="w-3.5 h-3.5" />
          Ready
        </span>
      );
    case "needs_review":
      return (
        <span
          title={errorMessage || "Please review extracted data"}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200 cursor-help"
        >
          <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
          Needs Review
        </span>
      );
    case "extracting":
    case "parsing":
    case "scoring":
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-sky-50 text-sky-800 border border-sky-200 animate-pulse">
          <Loader2 className="w-3.5 h-3.5 animate-spin text-sky-600" />
          {status.charAt(0).toUpperCase() + status.slice(1)}...
        </span>
      );
    case "failed":
      return (
        <span
          title={errorMessage || "Processing failed"}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-50 text-rose-800 border border-rose-200 cursor-help"
        >
          <XCircle className="w-3.5 h-3.5 text-rose-600" />
          Failed
        </span>
      );
    case "queued":
    default:
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200">
          <Clock className="w-3.5 h-3.5 text-slate-500" />
          Queued
        </span>
      );
  }
};
