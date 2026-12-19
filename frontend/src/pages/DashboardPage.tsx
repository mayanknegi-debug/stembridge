import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, BookOpen, Play, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import type { DocumentJobDetail, DocumentJobSummary } from "../types";

export function DashboardPage() {
  const { jobId } = useParams<{ jobId?: string }>();
  const [jobs, setJobs] = useState<DocumentJobSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>(jobId ?? "");
  const [job, setJob] = useState<DocumentJobDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [resuming, setResuming] = useState(false);

  useEffect(() => {
    if (jobId) setSelectedId(jobId);
  }, [jobId]);

  const loadJobs = useCallback(async () => {
    try {
      const list = await api.listDocuments();
      setJobs(list);
      if (!selectedId && list.length > 0) {
        setSelectedId(list[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load jobs.");
    }
  }, [selectedId]);

  const loadJobDetail = useCallback(async (id: string) => {
    if (!id) return;
    try {
      const detail = await api.getDocument(id);
      setJob(detail);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job details.");
    }
  }, []);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  useEffect(() => {
    if (!selectedId) return;
    loadJobDetail(selectedId);
    const interval = setInterval(() => {
      loadJobDetail(selectedId);
    }, 2500);
    return () => clearInterval(interval);
  }, [selectedId, loadJobDetail]);

  const handleResume = async () => {
    if (!job) return;
    setResuming(true);
    try {
      await api.resumeDocument(job.id);
      await loadJobDetail(job.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resume job.");
    } finally {
      setResuming(false);
    }
  };

  const progressPct =
    job && job.total_pages > 0 ? Math.round((job.processed_pages / job.total_pages) * 100) : 0;
  const isPaused = job?.status === "paused_quota" || job?.status === "paused_unavailable";
  const isDone = job?.status === "completed" || job?.status === "completed_with_warnings";

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">Processing Dashboard</h1>
          <p className="mt-1 text-slate-700">
            Live conversion progress, active Qwen-VL-OCR API, failover status, and token usage.
          </p>
        </div>

        {jobs.length > 0 && (
          <div>
            <label htmlFor="job-select" className="block text-xs font-semibold text-slate-700 mb-1">
              Select Job
            </label>
            <select
              id="job-select"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.document_title} ({j.status})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900">
          {error}
        </div>
      )}

      {!job ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center">
          <p className="text-slate-700">No processing jobs found yet.</p>
          <Link
            to="/upload"
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800"
          >
            Upload a PDF to begin
          </Link>
        </div>
      ) : (
        <div className="space-y-6" aria-live="polite">
          <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-slate-900">{job.document_title}</h2>
                <p className="text-sm text-slate-600">
                  File: {job.filename} &middot; Stage: <span className="font-mono">{job.current_stage}</span>
                </p>
              </div>
              <span
                className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wide ${
                  isDone
                    ? "bg-emerald-100 text-emerald-900"
                    : isPaused
                    ? "bg-amber-100 text-amber-900"
                    : job.status === "failed"
                    ? "bg-red-100 text-red-900"
                    : "bg-blue-100 text-blue-900"
                }`}
              >
                {job.status.replace(/_/g, " ")}
              </span>
            </div>

            <div>
              <div className="flex justify-between text-sm font-medium text-slate-700 mb-1.5">
                <span>
                  Pages Processed: {job.processed_pages} / {job.total_pages}
                </span>
                <span>{progressPct}%</span>
              </div>
              <div
                role="progressbar"
                aria-valuenow={progressPct}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Document processing progress"
                className="w-full h-3 bg-slate-200 rounded-full overflow-hidden"
              >
                <div
                  className="h-full bg-blue-700 transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 pt-2">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <p className="text-xs font-semibold text-slate-600 uppercase">Active AI API</p>
                <p className="mt-1 text-lg font-bold text-slate-900">
                  {job.active_api_id ? `API ${job.active_api_id} (Qwen-VL-OCR)` : "Idle / None"}
                </p>
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <p className="text-xs font-semibold text-slate-600 uppercase">Failover Status</p>
                <p className="mt-1 text-lg font-bold text-slate-900">
                  {job.failover_occurred ? "Failover Triggered" : "No Failover"}
                </p>
                {job.failover_reason && (
                  <p className="mt-1 text-xs text-amber-800">{job.failover_reason}</p>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <p className="text-xs font-semibold text-slate-600 uppercase">Token Usage</p>
                <p className="mt-1 text-lg font-bold text-slate-900">
                  {job.total_tokens_used.toLocaleString()} tokens
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  In: {job.prompt_tokens_used} / Out: {job.completion_tokens_used}
                </p>
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <p className="text-xs font-semibold text-slate-600 uppercase">Free-Quota-Only Mode</p>
                <p className="mt-1 text-lg font-bold text-slate-900 flex items-center gap-1.5">
                  <ShieldCheck className="w-5 h-5 text-emerald-700" aria-hidden="true" />
                  <span>{job.free_quota_only_enforced ? "Enforced" : "Disabled"}</span>
                </p>
              </div>
            </div>

            {job.error_message && (
              <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900">
                <p className="font-semibold">Error / Pause Reason</p>
                <p className="text-sm mt-1">{job.error_message}</p>
              </div>
            )}

            {job.warnings.length > 0 && (
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950">
                <p className="font-semibold flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4" aria-hidden="true" />
                  <span>Warnings ({job.warnings.length})</span>
                </p>
                <ul className="list-disc pl-5 mt-1 text-sm space-y-1">
                  {job.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-wrap gap-3 pt-2">
              {isPaused && (
                <button
                  type="button"
                  onClick={handleResume}
                  disabled={resuming}
                  className="inline-flex items-center gap-2 rounded-lg bg-amber-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-amber-800 disabled:opacity-60"
                >
                  <Play className="w-4 h-4" aria-hidden="true" />
                  <span>{resuming ? "Resuming..." : "Resume Job"}</span>
                </button>
              )}

              {isDone && (
                <Link
                  to={`/viewer/${job.id}`}
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800"
                >
                  <BookOpen className="w-4 h-4" aria-hidden="true" />
                  <span>Open Accessible Document Viewer</span>
                </Link>
              )}

              <button
                type="button"
                onClick={() => loadJobDetail(job.id)}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-100"
              >
                <RefreshCw className="w-4 h-4" aria-hidden="true" />
                <span>Refresh</span>
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
