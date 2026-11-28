import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ShieldCheck,
  Search,
  Filter,
  RefreshCw,
  Clock,
  User,
  Database,
  ArrowRight,
  FileText,
} from "lucide-react";
import { apiGetAuditLogs } from "../api";
import { AuditLogItem } from "../api/types";

export const AuditPage: React.FC = () => {
  const [entityFilter, setEntityFilter] = useState<string>("");
  const [actionFilter, setActionFilter] = useState<string>("");
  const [searchTerm, setSearchTerm] = useState<string>("");

  const {
    data: logs = [],
    isLoading,
    refetch,
    isRefetching,
  } = useQuery<AuditLogItem[]>({
    queryKey: ["auditLogs", entityFilter, actionFilter],
    queryFn: () =>
      apiGetAuditLogs({
        entity_type: entityFilter || undefined,
        action: actionFilter || undefined,
        limit: 150,
      }),
  });

  const filteredLogs = logs.filter((log) => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    const actionMatch = log.action.toLowerCase().includes(term);
    const entityMatch = log.entity_type.toLowerCase().includes(term);
    const detailMatch =
      JSON.stringify(log.new_value || {}).toLowerCase().includes(term) ||
      JSON.stringify(log.old_value || {}).toLowerCase().includes(term);
    return actionMatch || entityMatch || detailMatch;
  });

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold text-navy flex items-center gap-2">
            <ShieldCheck className="w-7 h-7 text-teal" />
            Audit Trail
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Immutable log of all recruiting actions, configuration updates, and profile edits for thesis reproducibility and compliance.
          </p>
        </div>

        <button
          onClick={() => refetch()}
          disabled={isLoading || isRefetching}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition-colors shadow-sm self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isRefetching ? "animate-spin" : ""}`} />
          Refresh Log
        </button>
      </div>

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          {/* Search Term */}
          <div className="relative min-w-[200px] flex-1 max-w-xs">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search actions or details..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-teal/30 focus:border-teal text-navy"
            />
          </div>

          {/* Filter by Entity */}
          <select
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white text-navy focus:outline-none"
          >
            <option value="">All Entity Types</option>
            <option value="job">Job</option>
            <option value="candidate">Candidate</option>
            <option value="user">User</option>
          </select>

          {/* Filter by Action */}
          <select
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white text-navy focus:outline-none"
          >
            <option value="">All Actions</option>
            <option value="CREATE_JOB">CREATE_JOB</option>
            <option value="UPDATE_JOB">UPDATE_JOB</option>
            <option value="DELETE_JOB">DELETE_JOB</option>
            <option value="UPLOAD_CVS">UPLOAD_CVS</option>
            <option value="UPDATE_CANDIDATE_PROFILE">UPDATE_CANDIDATE_PROFILE</option>
            <option value="RECORD_DECISION">RECORD_DECISION</option>
            <option value="RESCORE_CANDIDATES">RESCORE_CANDIDATES</option>
            <option value="RETRY_CANDIDATE">RETRY_CANDIDATE</option>
            <option value="EXPORT_JOB_SHORTLIST">EXPORT_JOB_SHORTLIST</option>
          </select>
        </div>

        <span className="text-xs text-slate-400 font-medium">
          Showing {filteredLogs.length} events
        </span>
      </div>

      {/* Logs Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {isLoading ? (
          <div className="py-20 text-center text-slate-500">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal mx-auto mb-2"></div>
            <span className="text-xs">Loading audit entries...</span>
          </div>
        ) : filteredLogs.length === 0 ? (
          <div className="py-16 text-center text-slate-400">
            <ShieldCheck className="w-8 h-8 mx-auto mb-2 text-slate-300" />
            <p className="text-sm">No audit logs matching selected filters.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4 w-36">Timestamp</th>
                  <th className="py-3 px-4 w-44">Action</th>
                  <th className="py-3 px-4 w-32">Entity</th>
                  <th className="py-3 px-4 w-24">User</th>
                  <th className="py-3 px-4">Event Details & Changes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-normal">
                {filteredLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/60 transition-colors">
                    {/* Timestamp */}
                    <td className="py-3 px-4 text-slate-500 font-mono whitespace-nowrap">
                      {new Date(log.created_at).toLocaleString()}
                    </td>

                    {/* Action */}
                    <td className="py-3 px-4">
                      <span className="inline-block px-2 py-0.5 rounded font-mono font-bold text-[11px] bg-slate-100 text-slate-800 border border-slate-200">
                        {log.action}
                      </span>
                    </td>

                    {/* Entity */}
                    <td className="py-3 px-4">
                      <span className="capitalize font-medium text-slate-700">
                        {log.entity_type}
                      </span>
                      {log.entity_id && (
                        <span className="font-mono text-slate-400 ml-1">
                          #{log.entity_id}
                        </span>
                      )}
                    </td>

                    {/* User */}
                    <td className="py-3 px-4 font-mono text-slate-600">
                      User #{log.user_id || "Sys"}
                    </td>

                    {/* Detail Changes */}
                    <td className="py-3 px-4">
                      <div className="font-mono text-[11px] text-slate-600 max-w-xl truncate">
                        {log.new_value ? (
                          <span>
                            {JSON.stringify(log.new_value)}
                          </span>
                        ) : log.old_value ? (
                          <span className="text-slate-400">
                            Deleted: {JSON.stringify(log.old_value)}
                          </span>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
