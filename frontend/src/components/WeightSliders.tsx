import React from "react";
import { JobWeights } from "../api/types";

interface WeightSlidersProps {
  weights: JobWeights;
  onChange: (weights: JobWeights) => void;
  disabled?: boolean;
}

export const WeightSliders: React.FC<WeightSlidersProps> = ({ weights, onChange, disabled = false }) => {
  // Convert 0.0 - 1.0 to percentages 0 - 100
  const skillsPct = Math.round(weights.skills * 100);
  const expPct = Math.round(weights.experience * 100);
  const eduPct = Math.round(weights.education * 100);
  const langPct = Math.round(weights.language * 100);

  const handleSliderChange = (changedKey: keyof JobWeights, newRawValue: number) => {
    const newVal = Math.max(0, Math.min(100, newRawValue));
    const oldVal = Math.round(weights[changedKey] * 100);
    const diff = newVal - oldVal;

    if (diff === 0) return;

    // Distribute diff inversely to other 3 sliders
    const otherKeys: (keyof JobWeights)[] = (["skills", "experience", "education", "language"] as (keyof JobWeights)[]).filter(
      (k) => k !== changedKey
    );

    const otherSum = otherKeys.reduce((acc, k) => acc + Math.round(weights[k] * 100), 0);

    let updatedPcts: Record<keyof JobWeights, number> = {
      skills: skillsPct,
      experience: expPct,
      education: eduPct,
      language: langPct,
      [changedKey]: newVal,
    };

    if (otherSum > 0) {
      let remainingDiff = diff;
      otherKeys.forEach((k, idx) => {
        if (idx === otherKeys.length - 1) {
          updatedPcts[k] = Math.max(0, 100 - newVal - otherKeys.slice(0, -1).reduce((acc, ok) => acc + updatedPcts[ok], 0));
        } else {
          const ratio = Math.round(weights[k] * 100) / otherSum;
          const deduction = Math.round(diff * ratio);
          updatedPcts[k] = Math.max(0, Math.round(weights[k] * 100) - deduction);
          remainingDiff -= deduction;
        }
      });
    } else {
      // Split equally among others
      const each = Math.floor((100 - newVal) / 3);
      otherKeys.forEach((k, i) => {
        updatedPcts[k] = i === 2 ? 100 - newVal - (each * 2) : each;
      });
    }

    // Convert back to 0.0 - 1.0 summing strictly to 1.0
    const total = Object.values(updatedPcts).reduce((a, b) => a + b, 0);
    onChange({
      skills: Number((updatedPcts.skills / total).toFixed(4)),
      experience: Number((updatedPcts.experience / total).toFixed(4)),
      education: Number((updatedPcts.education / total).toFixed(4)),
      language: Number((updatedPcts.language / total).toFixed(4)),
    });
  };

  const applyPreset = (s: number, exp: number, edu: number, l: number) => {
    onChange({
      skills: s,
      experience: exp,
      education: edu,
      language: l,
    });
  };

  return (
    <div className="space-y-4 bg-white p-5 rounded-xl border border-slate-200">
      <div className="flex items-center justify-between">
        <div>
          <h4 className="text-sm font-bold text-navy">Scoring Weight Distribution</h4>
          <p className="text-xs text-slate-500">Sliders are interlocked to always sum to exactly 100%.</p>
        </div>
        <div className="flex gap-1.5 text-xs">
          <button
            type="button"
            disabled={disabled}
            onClick={() => applyPreset(0.45, 0.30, 0.15, 0.10)}
            className="px-2 py-1 bg-slate-100 hover:bg-slate-200 rounded text-slate-700 font-medium transition-colors"
          >
            Default (45/30/15/10)
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => applyPreset(0.60, 0.25, 0.10, 0.05)}
            className="px-2 py-1 bg-slate-100 hover:bg-slate-200 rounded text-slate-700 font-medium transition-colors"
          >
            Skill-heavy
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => applyPreset(0.35, 0.45, 0.10, 0.10)}
            className="px-2 py-1 bg-slate-100 hover:bg-slate-200 rounded text-slate-700 font-medium transition-colors"
          >
            Exp-heavy
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
        {/* Skills */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-semibold">
            <span className="text-teal-dark flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-teal inline-block" />
              Skills Weight
            </span>
            <span className="font-mono">{skillsPct}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="100"
            value={skillsPct}
            disabled={disabled}
            onChange={(e) => handleSliderChange("skills", Number(e.target.value))}
            className="w-full accent-teal h-2 bg-slate-200 rounded-lg cursor-pointer"
          />
        </div>

        {/* Experience */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-semibold">
            <span className="text-navy flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-navy-light inline-block" />
              Experience Duration & Relevance
            </span>
            <span className="font-mono">{expPct}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="100"
            value={expPct}
            disabled={disabled}
            onChange={(e) => handleSliderChange("experience", Number(e.target.value))}
            className="w-full accent-navy h-2 bg-slate-200 rounded-lg cursor-pointer"
          />
        </div>

        {/* Education */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-semibold">
            <span className="text-amber-800 flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-accent inline-block" />
              Education Degree Level
            </span>
            <span className="font-mono">{eduPct}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="100"
            value={eduPct}
            disabled={disabled}
            onChange={(e) => handleSliderChange("education", Number(e.target.value))}
            className="w-full accent-accent h-2 bg-slate-200 rounded-lg cursor-pointer"
          />
        </div>

        {/* Language */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs font-semibold">
            <span className="text-slate-700 flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-slate-600 inline-block" />
              Languages & Proficiency
            </span>
            <span className="font-mono">{langPct}%</span>
          </div>
          <input
            type="range"
            min="0"
            max="100"
            value={langPct}
            disabled={disabled}
            onChange={(e) => handleSliderChange("language", Number(e.target.value))}
            className="w-full accent-slate-600 h-2 bg-slate-200 rounded-lg cursor-pointer"
          />
        </div>
      </div>
    </div>
  );
};
