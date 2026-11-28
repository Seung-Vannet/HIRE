import React from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useQuery } from "@tanstack/react-query";
import { apiGetConfig } from "../api";
import { ShieldCheck, LogOut, Briefcase, Plus, AlertCircle, FileSearch } from "lucide-react";

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const { data: config } = useQuery({
    queryKey: ["publicConfig"],
    queryFn: apiGetConfig,
    staleTime: 60000,
  });

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const isActive = (path: string) => location.pathname === path;

  return (
    <header className="sticky top-0 z-50 bg-white border-b border-slate-200 shadow-sm">
      {/* Banner if external LLM is active */}
      {config?.is_external_llm && (
        <div className="bg-amber-500 text-slate-900 px-4 py-1 text-xs font-semibold flex items-center justify-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>Notice: Live External LLM Provider ({config.llm_provider} / {config.llm_model}) is active. Data is transmitted to external API.</span>
        </div>
      )}

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-8">
          <Link to="/jobs" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-navy flex items-center justify-center text-white shadow-sm group-hover:bg-navy-light transition-colors">
              <FileSearch className="w-5 h-5 text-teal" />
            </div>
            <div>
              <span className="text-lg font-bold text-navy tracking-tight">HIRE</span>
              <span className="hidden sm:inline-block ml-2 text-xs font-medium px-2 py-0.5 rounded bg-teal-light text-teal-dark border border-teal/20">
                Explainable MVP
              </span>
            </div>
          </Link>

          {/* Navigation Links */}
          <nav className="hidden md:flex items-center gap-1">
            <Link
              to="/jobs"
              className={`px-3 py-2 rounded-lg text-sm font-semibold transition-colors flex items-center gap-2 ${
                isActive("/jobs")
                  ? "bg-navy-50 text-navy"
                  : "text-slate-600 hover:text-navy hover:bg-slate-100"
              }`}
            >
              <Briefcase className="w-4 h-4" />
              Jobs
            </Link>
            <Link
              to="/jobs/new"
              className={`px-3 py-2 rounded-lg text-sm font-semibold transition-colors flex items-center gap-2 ${
                isActive("/jobs/new")
                  ? "bg-navy-50 text-navy"
                  : "text-slate-600 hover:text-navy hover:bg-slate-100"
              }`}
            >
              <Plus className="w-4 h-4" />
              New Job
            </Link>
            <Link
              to="/audit"
              className={`px-3 py-2 rounded-lg text-sm font-semibold transition-colors flex items-center gap-2 ${
                isActive("/audit")
                  ? "bg-navy-50 text-navy"
                  : "text-slate-600 hover:text-navy hover:bg-slate-100"
              }`}
            >
              <ShieldCheck className="w-4 h-4" />
              Audit Log
            </Link>
          </nav>
        </div>

        {/* Right Account & Actions */}
        <div className="flex items-center gap-4">
          <div className="hidden sm:flex flex-col text-right">
            <span className="text-sm font-semibold text-slate-800">{user?.email}</span>
            <span className="text-xs text-teal font-medium flex items-center justify-end gap-1">
              <ShieldCheck className="w-3.5 h-3.5" />
              {user?.role || "HR Admin"}
            </span>
          </div>

          <button
            onClick={handleLogout}
            title="Log out"
            className="p-2 text-slate-500 hover:text-coral hover:bg-coral-light/50 rounded-lg transition-colors"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </header>
  );
};
