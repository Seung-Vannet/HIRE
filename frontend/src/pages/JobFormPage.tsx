import React, { useState, useEffect } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Briefcase,
  Sparkles,
  ArrowLeft,
  Plus,
  Trash2,
  Check,
  AlertCircle,
  EyeOff,
  Eye,
  Sliders,
  HelpCircle,
} from "lucide-react";
import {
  apiCreateJob,
  apiGetJob,
  apiUpdateJob,
  apiParseDescription,
} from "../api";
import {
  JobWeights,
  SkillRequirement,
  LanguageRequirement,
  JobCreatePayload,
} from "../api/types";
import { WeightSliders } from "../components/WeightSliders";

const DEFAULT_WEIGHTS: JobWeights = {
  skills: 0.45,
  experience: 0.3,
  education: 0.15,
  language: 0.1,
};

export const JobFormPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const jobId = id ? parseInt(id, 10) : undefined;
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Form State
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [mustHaveSkills, setMustHaveSkills] = useState<SkillRequirement[]>([]);
  const [niceToHaveSkills, setNiceToHaveSkills] = useState<SkillRequirement[]>([]);
  const [requiredYears, setRequiredYears] = useState<number>(3.0);
  const [educationLevel, setEducationLevel] = useState<"any" | "bachelor" | "master" | "phd">("bachelor");
  const [requiredLanguages, setRequiredLanguages] = useState<LanguageRequirement[]>([
    { name: "English", min_level: "fluent" },
  ]);
  const [weights, setWeights] = useState<JobWeights>(DEFAULT_WEIGHTS);
  const [blindMode, setBlindMode] = useState<boolean>(true);

  // New Skill Input state
  const [newMustSkill, setNewMustSkill] = useState("");
  const [newMustImportance, setNewMustImportance] = useState<number>(5);
  const [newNiceSkill, setNewNiceSkill] = useState("");
  const [newNiceImportance, setNewNiceImportance] = useState<number>(3);

  // New Language Input state
  const [newLangName, setNewLangName] = useState("");
  const [newLangLevel, setNewLangLevel] = useState("fluent");

  // Suggesting State
  const [isSuggesting, setIsSuggesting] = useState(false);
  const [suggestMessage, setSuggestMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Fetch job if editing
  const { data: existingJob, isLoading: isLoadingJob } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => apiGetJob(jobId!),
    enabled: isEdit && !isNaN(jobId!),
  });

  useEffect(() => {
    if (existingJob) {
      setTitle(existingJob.title || "");
      setDescription(existingJob.description || "");
      setMustHaveSkills(existingJob.must_have_skills || []);
      setNiceToHaveSkills(existingJob.nice_to_have_skills || []);
      setRequiredYears(existingJob.required_years ?? 3.0);
      setEducationLevel(existingJob.education_level || "bachelor");
      setRequiredLanguages(existingJob.required_languages || []);
      setWeights(existingJob.weights || DEFAULT_WEIGHTS);
      setBlindMode(existingJob.blind_mode ?? true);
    }
  }, [existingJob]);

  // Suggest requirements mutation
  const handleSuggestRequirements = async () => {
    if (!description.trim()) {
      setErrorMessage("Please enter or paste a job description first.");
      return;
    }
    setErrorMessage(null);
    setIsSuggesting(true);
    setSuggestMessage(null);

    try {
      const result = await apiParseDescription(description);
      if (result.title && !title) {
        setTitle(result.title);
      }
      if (result.must_have_skills && result.must_have_skills.length > 0) {
        setMustHaveSkills(result.must_have_skills);
      }
      if (result.nice_to_have_skills && result.nice_to_have_skills.length > 0) {
        setNiceToHaveSkills(result.nice_to_have_skills);
      }
      if (result.required_years !== undefined) {
        setRequiredYears(result.required_years);
      }
      if (result.education_level) {
        setEducationLevel(result.education_level);
      }
      if (result.required_languages && result.required_languages.length > 0) {
        setRequiredLanguages(result.required_languages);
      }
      setSuggestMessage("Requirements successfully extracted from description! You can edit them below.");
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to suggest requirements.");
    } finally {
      setIsSuggesting(false);
    }
  };

  // Add / Remove Skills
  const addMustSkill = () => {
    const trimmed = newMustSkill.trim();
    if (!trimmed) return;
    if (mustHaveSkills.some((s) => s.name.toLowerCase() === trimmed.toLowerCase())) return;
    setMustHaveSkills([...mustHaveSkills, { name: trimmed, importance: newMustImportance }]);
    setNewMustSkill("");
  };

  const removeMustSkill = (index: number) => {
    setMustHaveSkills(mustHaveSkills.filter((_, i) => i !== index));
  };

  const addNiceSkill = () => {
    const trimmed = newNiceSkill.trim();
    if (!trimmed) return;
    if (niceToHaveSkills.some((s) => s.name.toLowerCase() === trimmed.toLowerCase())) return;
    setNiceToHaveSkills([...niceToHaveSkills, { name: trimmed, importance: newNiceImportance }]);
    setNewNiceSkill("");
  };

  const removeNiceSkill = (index: number) => {
    setNiceToHaveSkills(niceToHaveSkills.filter((_, i) => i !== index));
  };

  // Add / Remove Languages
  const addLanguage = () => {
    const trimmed = newLangName.trim();
    if (!trimmed) return;
    if (requiredLanguages.some((l) => l.name.toLowerCase() === trimmed.toLowerCase())) return;
    setRequiredLanguages([...requiredLanguages, { name: trimmed, min_level: newLangLevel }]);
    setNewLangName("");
  };

  const removeLanguage = (index: number) => {
    setRequiredLanguages(requiredLanguages.filter((_, i) => i !== index));
  };

  // Save Mutation
  const saveMutation = useMutation({
    mutationFn: async (payload: JobCreatePayload) => {
      if (isEdit && jobId) {
        return apiUpdateJob(jobId, payload);
      } else {
        return apiCreateJob(payload);
      }
    },
    onSuccess: (savedJob) => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["job", savedJob.id] });
      navigate(`/jobs/${savedJob.id}`);
    },
    onError: (err) => {
      setErrorMessage(err instanceof Error ? err.message : "Failed to save job.");
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setErrorMessage("Job title is required.");
      return;
    }

    const payload: JobCreatePayload = {
      title: title.trim(),
      description: description.trim(),
      must_have_skills: mustHaveSkills,
      nice_to_have_skills: niceToHaveSkills,
      required_years: Number(requiredYears) || 0,
      education_level: educationLevel,
      required_languages: requiredLanguages,
      weights,
      blind_mode: blindMode,
    };

    saveMutation.mutate(payload);
  };

  if (isEdit && isLoadingJob) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mr-3"></div>
        <span>Loading job details...</span>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Top Navigation */}
      <div className="flex items-center justify-between">
        <Link
          to={isEdit && jobId ? `/jobs/${jobId}` : "/jobs"}
          className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-navy transition-colors font-medium"
        >
          <ArrowLeft className="w-4 h-4" />
          {isEdit ? "Back to Job" : "Back to Jobs"}
        </Link>
        <span className="text-xs text-slate-400 font-mono">
          {isEdit ? `Editing Job #${jobId}` : "New Position"}
        </span>
      </div>

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-navy flex items-center gap-2">
          <Briefcase className="w-6 h-6 text-teal" />
          {isEdit ? "Edit Recruitment Job" : "Create New Recruitment Job"}
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Define objective requirements, weights, and scoring criteria. The system uses these to explainably score candidates.
        </p>
      </div>

      {/* Error & Success Messages */}
      {errorMessage && (
        <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 flex items-center gap-2 text-sm">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {suggestMessage && (
        <div className="p-4 rounded-lg bg-teal/10 border border-teal/20 text-teal-dark flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-teal flex-shrink-0" />
          <span>{suggestMessage}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Section 1: Basic Info & Description */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-navy">1. Position Overview</h2>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Job Title <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Senior Python Backend Developer"
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-sm text-navy"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
                Job Description
              </label>
              <button
                type="button"
                onClick={handleSuggestRequirements}
                disabled={isSuggesting || !description.trim()}
                className="inline-flex items-center gap-1.5 px-3 py-1 bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 rounded-md text-xs font-semibold transition-colors disabled:opacity-50"
              >
                <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                {isSuggesting ? "Analyzing with AI..." : "Suggest Requirements from Description"}
              </button>
            </div>
            <textarea
              rows={5}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Paste the full job posting or requirements text here. Click 'Suggest Requirements' above to automatically extract skills, experience, and education."
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-sm text-navy leading-relaxed font-sans"
            />
          </div>
        </div>

        {/* Section 2: Must-Have Skills */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-navy flex items-center gap-2">
                2. Must-Have Skills (Importance 1-5)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Essential requirements. Skills with importance 5 act as knockout criteria in Method C.
              </p>
            </div>
            <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
              {mustHaveSkills.length} defined
            </span>
          </div>

          {/* Current Must-Have Skills Chips */}
          <div className="flex flex-wrap gap-2 min-h-[38px] p-2 bg-slate-50 rounded-lg border border-slate-200">
            {mustHaveSkills.length === 0 ? (
              <span className="text-xs text-slate-400 italic py-1">No must-have skills added yet.</span>
            ) : (
              mustHaveSkills.map((skill, index) => (
                <span
                  key={index}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium border ${
                    skill.importance === 5
                      ? "bg-rose-50 text-rose-800 border-rose-200"
                      : "bg-white text-navy border-slate-200 shadow-sm"
                  }`}
                >
                  <span>{skill.name}</span>
                  <span className="px-1 py-0.2 bg-slate-200/70 text-slate-600 rounded text-[10px] font-bold">
                    ★{skill.importance}
                  </span>
                  <button
                    type="button"
                    onClick={() => removeMustSkill(index)}
                    className="text-slate-400 hover:text-rose-600 ml-0.5"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </span>
              ))
            )}
          </div>

          {/* Add Must-Have Skill Input */}
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={newMustSkill}
              onChange={(e) => setNewMustSkill(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addMustSkill();
                }
              }}
              placeholder="e.g. Python, FastAPI, Docker"
              className="flex-1 px-3 py-1.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal"
            />
            <div className="flex items-center gap-2">
              <label className="text-xs text-slate-500 font-medium whitespace-nowrap">Importance:</label>
              <select
                value={newMustImportance}
                onChange={(e) => setNewMustImportance(Number(e.target.value))}
                className="px-2 py-1.5 rounded-lg border border-slate-300 text-xs bg-white text-navy focus:outline-none"
              >
                <option value={5}>5 (Knockout if missing)</option>
                <option value={4}>4 (Very High)</option>
                <option value={3}>3 (High)</option>
                <option value={2}>2 (Medium)</option>
                <option value={1}>1 (Low)</option>
              </select>
              <button
                type="button"
                onClick={addMustSkill}
                className="px-3 py-1.5 bg-teal hover:bg-teal-dark text-white rounded-lg text-xs font-semibold flex items-center gap-1 transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                Add
              </button>
            </div>
          </div>
        </div>

        {/* Section 3: Nice-to-Have Skills */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-navy">
                3. Nice-to-Have Skills (Importance 1-5)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Bonus qualifications that give additional score weight but never trigger knockout.
              </p>
            </div>
            <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
              {niceToHaveSkills.length} defined
            </span>
          </div>

          <div className="flex flex-wrap gap-2 min-h-[38px] p-2 bg-slate-50 rounded-lg border border-slate-200">
            {niceToHaveSkills.length === 0 ? (
              <span className="text-xs text-slate-400 italic py-1">No nice-to-have skills added yet.</span>
            ) : (
              niceToHaveSkills.map((skill, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-white text-navy border border-slate-200 shadow-sm"
                >
                  <span>{skill.name}</span>
                  <span className="px-1 py-0.2 bg-slate-200/70 text-slate-600 rounded text-[10px] font-bold">
                    ★{skill.importance}
                  </span>
                  <button
                    type="button"
                    onClick={() => removeNiceSkill(index)}
                    className="text-slate-400 hover:text-rose-600 ml-0.5"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </span>
              ))
            )}
          </div>

          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={newNiceSkill}
              onChange={(e) => setNewNiceSkill(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addNiceSkill();
                }
              }}
              placeholder="e.g. Kubernetes, GraphQL, Celery"
              className="flex-1 px-3 py-1.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal"
            />
            <div className="flex items-center gap-2">
              <label className="text-xs text-slate-500 font-medium whitespace-nowrap">Importance:</label>
              <select
                value={newNiceImportance}
                onChange={(e) => setNewNiceImportance(Number(e.target.value))}
                className="px-2 py-1.5 rounded-lg border border-slate-300 text-xs bg-white text-navy focus:outline-none"
              >
                <option value={4}>4 (High bonus)</option>
                <option value={3}>3 (Medium bonus)</option>
                <option value={2}>2 (Low bonus)</option>
                <option value={1}>1 (Minor)</option>
              </select>
              <button
                type="button"
                onClick={addNiceSkill}
                className="px-3 py-1.5 bg-slate-700 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold flex items-center gap-1 transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                Add
              </button>
            </div>
          </div>
        </div>

        {/* Section 4: Experience, Education, and Languages */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <h2 className="text-base font-semibold text-navy">
            4. Experience, Education & Languages
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Required Experience (Years)
              </label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="30"
                value={requiredYears}
                onChange={(e) => setRequiredYears(parseFloat(e.target.value) || 0)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-navy"
              />
              <p className="text-[11px] text-slate-400 mt-1">
                Candidates with relevant experience $\ge$ this number receive full experience score (1.0).
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Minimum Education Level
              </label>
              <select
                value={educationLevel}
                onChange={(e) =>
                  setEducationLevel(e.target.value as "any" | "bachelor" | "master" | "phd")
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-navy bg-white"
              >
                <option value="any">Any Level (No requirement)</option>
                <option value="bachelor">Bachelor's Degree or higher</option>
                <option value="master">Master's Degree or higher</option>
                <option value="phd">Doctorate / Ph.D.</option>
              </select>
              <p className="text-[11px] text-slate-400 mt-1">
                Failing to meet minimum degree triggers knockout if set above 'Any'.
              </p>
            </div>
          </div>

          {/* Languages */}
          <div className="border-t border-slate-100 pt-4 space-y-3">
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Required Languages
            </label>

            <div className="flex flex-wrap gap-2">
              {requiredLanguages.map((lang, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-slate-100 text-slate-800 border border-slate-200"
                >
                  <span className="font-semibold">{lang.name}:</span>
                  <span className="capitalize text-slate-600">{lang.min_level}</span>
                  <button
                    type="button"
                    onClick={() => removeLanguage(index)}
                    className="text-slate-400 hover:text-rose-600 ml-1"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={newLangName}
                onChange={(e) => setNewLangName(e.target.value)}
                placeholder="e.g. English, German, Vietnamese"
                className="flex-1 px-3 py-1.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal"
              />
              <select
                value={newLangLevel}
                onChange={(e) => setNewLangLevel(e.target.value)}
                className="px-2 py-1.5 rounded-lg border border-slate-300 text-xs bg-white text-navy focus:outline-none"
              >
                <option value="basic">Basic (A1/A2)</option>
                <option value="conversational">Conversational (B1/B2)</option>
                <option value="fluent">Fluent (C1)</option>
                <option value="native">Native (C2)</option>
              </select>
              <button
                type="button"
                onClick={addLanguage}
                className="px-3 py-1.5 bg-slate-700 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold flex items-center gap-1 transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Language
              </button>
            </div>
          </div>
        </div>

        {/* Section 5: Weights Sliders */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-navy flex items-center gap-2">
                <Sliders className="w-4 h-4 text-teal" />
                5. Scoring Weights (Must sum to 100%)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Adjust the relative importance of skills, experience, education, and language in candidate totals.
              </p>
            </div>
          </div>

          <WeightSliders weights={weights} onChange={setWeights} />
        </div>

        {/* Section 6: Blind Mode */}
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <h2 className="text-base font-semibold text-navy flex items-center gap-2">
            <EyeOff className="w-4 h-4 text-indigo-600" />
            6. Blind Screening Mode
          </h2>
          <div className="flex items-start justify-between gap-4 p-3 rounded-lg bg-indigo-50/50 border border-indigo-100">
            <div>
              <div className="text-sm font-semibold text-navy">
                Enable Blind Mode for Initial Screening
              </div>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                When enabled, candidate personal identifiers (name, email, phone, location) and gender cues are redacted from the raw text and hidden in candidate rankings. Only verified professional qualifications are visible until shortlisted.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setBlindMode(!blindMode)}
              className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                blindMode ? "bg-indigo-600" : "bg-slate-300"
              }`}
            >
              <span
                className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                  blindMode ? "translate-x-5" : "translate-x-0"
                }`}
              />
            </button>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
          <button
            type="button"
            onClick={() => navigate(isEdit && jobId ? `/jobs/${jobId}` : "/jobs")}
            className="px-5 py-2.5 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-100 font-medium text-sm transition-colors"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={saveMutation.isPending}
            className="px-6 py-2.5 rounded-lg bg-teal hover:bg-teal-dark text-white font-semibold text-sm shadow-sm transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {saveMutation.isPending ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                Saving...
              </>
            ) : isEdit ? (
              "Save Changes"
            ) : (
              "Create Job"
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
