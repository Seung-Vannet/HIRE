import React from "react";
import { Subscores } from "../api/types";

interface ScoreBarProps {
  score: number; // 0.0 to 1.0
  subscores?: Subscores;
  showSubscores?: boolean;
}

export const ScoreBar: React.FC<ScoreBarProps> = ({ score, subscores, showSubscores = true }) => {
  const percent = Math.round(score * 100);

  // Color logic
  let barColor = "bg-teal";
  let textColor = "text-teal-dark";
  if (percent < 50) {
    barColor = "bg-coral";
    textColor = "text-coral-dark";
  } else if (percent < 75) {
    barColor = "bg-accent";
    textColor = "text-amber-800";
  }

  return (
    <div className="w-full space-y-1.5">
      {/* Total Score Bar */}
      <div className="flex items-center justify-between gap-3">
        <div className="w-full bg-slate-200 h-2.5 rounded-full overflow-hidden">
          <div
            className={`h-full ${barColor} transition-all duration-500 rounded-full`}
            style={{ width: `${percent}%` }}
          />
        </div>
        <span className={`text-sm font-bold font-mono ${textColor} min-w-[40px] text-right`}>
          {percent}%
        </span>
      </div>

      {/* Sub-score mini-bars */}
      {showSubscores && subscores && (
        <div className="grid grid-cols-4 gap-2 pt-1 text-[11px] text-slate-500 font-medium">
          <div>
            <div className="flex justify-between text-[10px]">
              <span>Skills</span>
              <span className="font-mono">{Math.round(subscores.skills * 100)}%</span>
            </div>
            <div className="h-1 bg-slate-200 rounded-full mt-0.5 overflow-hidden">
              <div
                className="h-full bg-teal"
                style={{ width: `${Math.round(subscores.skills * 100)}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-[10px]">
              <span>Exp</span>
              <span className="font-mono">{Math.round(subscores.experience * 100)}%</span>
            </div>
            <div className="h-1 bg-slate-200 rounded-full mt-0.5 overflow-hidden">
              <div
                className="h-full bg-navy-light"
                style={{ width: `${Math.round(subscores.experience * 100)}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-[10px]">
              <span>Edu</span>
              <span className="font-mono">{Math.round(subscores.education * 100)}%</span>
            </div>
            <div className="h-1 bg-slate-200 rounded-full mt-0.5 overflow-hidden">
              <div
                className="h-full bg-accent"
                style={{ width: `${Math.round(subscores.education * 100)}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-[10px]">
              <span>Lang</span>
              <span className="font-mono">{Math.round(subscores.language * 100)}%</span>
            </div>
            <div className="h-1 bg-slate-200 rounded-full mt-0.5 overflow-hidden">
              <div
                className="h-full bg-slate-600"
                style={{ width: `${Math.round(subscores.language * 100)}%` }}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
