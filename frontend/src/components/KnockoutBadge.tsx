import React from "react";
import { KnockoutResult } from "../api/types";
import { CheckCircle2, XCircle } from "lucide-react";

interface KnockoutBadgeProps {
  knockout: KnockoutResult;
}

export const KnockoutBadge: React.FC<KnockoutBadgeProps> = ({ knockout }) => {
  if (knockout.passed) {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
        <CheckCircle2 className="w-3.5 h-3.5" />
        Pass
      </span>
    );
  }

  const tooltipText = knockout.failed_requirements.join(", ");

  return (
    <span
      title={`Knockout failed: ${tooltipText}`}
      className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-300 cursor-help"
    >
      <XCircle className="w-3.5 h-3.5 text-rose-600" />
      Knockout
    </span>
  );
};
