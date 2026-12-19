import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Play, Trash2 } from "lucide-react";
import { api } from "../api/client";
import type { DocumentJobSummary } from "../types";

export function HistoryPage() {
  const [jobs, setJobs] = useState<DocumentJobSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setJobs(await api.listDocuments());
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load history.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleResume = async (id: string) => {
    await api.resumeDocument(id);
    await load();
  };

  const handleDelete = async (id: string) => {
    await api.deleteDocument(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">Processing History</h1>
        <p className="mt-1 text-slate-700">
          Review previous conversions, resume paused jobs, or open accessible HTML outputs.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900">
          {error}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <caption className="sr-only">Document conversion processing history</caption>
          <thead className="bg-slate-50">
            <tr>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Document</th>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Status</th>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Pages</th>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Failover</th>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Tokens</th>
              <th scope="col" className="px-4 py-3 text-left font-semibold text-slate-800">Uncertain</th>
              <th scope="col" className="px-4 py-3 text-right font-semibold text-slate-800">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-slate-600">
                  No documents processed yet.
                </td>
              </tr>
            ) : (
              jobs.map((j) => {
                const isPaused = j.status === "paused_quota" || j.status === "paused_unavailable";
                const isDone = j.status === "completed" || j.status === "completed_with_warnings";
                return (
                  <tr key={j.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link to={`/dashboard/${j.id}`} className="font-semibold text-blue-700 hover:underline">
                        {j.document_title}
                      </Link>
                      <p className="text-xs text-slate-500">{j.filename}</p>
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-800">{j.status.replace(/_/g, " ")}</td>
                    <td className="px-4 py-3 text-slate-700">
                      {j.processed_pages} / {j.total_pages}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{j.failover_occurred ? "Yes" : "No"}</td>
                    <td className="px-4 py-3 text-slate-700">{j.total_tokens_used.toLocaleString()}</td>
                    <td className="px-4 py-3 text-slate-700">{j.uncertain_count}</td>
                    <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                      {isDone && (
                        <Link
                          to={`/viewer/${j.id}`}
                          className="inline-flex items-center gap-1 rounded-md bg-blue-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-800"
                        >
                          <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>View</span>
                        </Link>
                      )}
                      {isPaused && (
                        <button
                          type="button"
                          onClick={() => handleResume(j.id)}
                          className="inline-flex items-center gap-1 rounded-md bg-amber-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
                        >
                          <Play className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>Resume</span>
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => handleDelete(j.id)}
                        aria-label={`Delete ${j.document_title}`}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                      >
                        <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                        <span>Delete</span>
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
