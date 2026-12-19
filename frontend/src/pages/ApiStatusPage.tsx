import { useEffect, useState } from "react";
import { AlertTriangle, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import type { ApiStatusResponse } from "../types";

export function ApiStatusPage() {
  const [status, setStatus] = useState<ApiStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api
      .getApiStatus()
      .then((s) => {
        setStatus(s);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load API status."));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">API Status &amp; Usage</h1>
          <p className="mt-1 text-slate-700">
            Independent health, failover, and token usage monitoring for the two configured Qwen-VL-OCR providers.
          </p>
        </div>

        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100"
        >
          <RefreshCw className="w-4 h-4" aria-hidden="true" />
          <span>Refresh Status</span>
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900">
          {error}
        </div>
      )}

      {status && (
        <>
          <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 mt-0.5 shrink-0" aria-hidden="true" />
            <div className="text-sm">
              <p className="font-bold">Shared Quota Notice</p>
              <p className="mt-0.5">{status.shared_quota_notice}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-xs font-semibold uppercase text-slate-600">Primary API</p>
              <p className="mt-1 text-lg font-bold text-slate-900">API {status.primary_api}</p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-xs font-semibold uppercase text-slate-600">Automatic Failover</p>
              <p className="mt-1 text-lg font-bold text-slate-900">
                {status.failover_enabled ? "Enabled (API 1 ↔ API 2)" : "Disabled"}
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-xs font-semibold uppercase text-slate-600">Free-Quota-Only Mode</p>
              <p className="mt-1 text-lg font-bold text-slate-900 flex items-center gap-1.5">
                <ShieldCheck className="w-5 h-5 text-emerald-700" aria-hidden="true" />
                <span>{status.free_quota_only ? "Active (Paid Blocked)" : "Off"}</span>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {status.providers.map((p) => (
              <section
                key={p.api_id}
                aria-labelledby={`provider-${p.api_id}-heading`}
                className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <h2 id={`provider-${p.api_id}-heading`} className="text-lg font-bold text-slate-900">
                    {p.label}
                  </h2>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase ${
                      p.status === "healthy"
                        ? "bg-emerald-100 text-emerald-900"
                        : p.status === "unconfigured"
                        ? "bg-slate-200 text-slate-800"
                        : "bg-amber-100 text-amber-900"
                    }`}
                  >
                    {p.status.replace(/_/g, " ")}
                  </span>
                </div>

                <dl className="grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <dt className="text-xs text-slate-600">Configured</dt>
                    <dd className="font-semibold text-slate-900">{p.configured ? "Yes (key hidden)" : "No"}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-600">Model ID</dt>
                    <dd className="font-mono text-slate-900">{p.model_id}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-600">Endpoint Host</dt>
                    <dd className="font-mono text-xs text-slate-900 break-all">{p.base_url_host}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-600">Requests (OK / Fail)</dt>
                    <dd className="font-semibold text-slate-900">
                      {p.requests_total} ({p.requests_success} / {p.requests_failed})
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-600">Total Tokens</dt>
                    <dd className="font-semibold text-slate-900">{p.total_tokens_total.toLocaleString()}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-600">Paid Tier Flag</dt>
                    <dd className="font-semibold text-slate-900">{p.is_paid_marked ? "Paid" : "Free Tier"}</dd>
                  </div>
                </dl>

                {p.last_error && (
                  <p className="text-xs text-red-800 bg-red-50 border border-red-200 rounded-lg p-2.5">
                    Last error: {p.last_error}
                  </p>
                )}
              </section>
            ))}
          </div>

          <section aria-labelledby="usage-logs-heading" className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h2 id="usage-logs-heading" className="text-lg font-bold text-slate-900 mb-4">
              Recent API Usage &amp; Failover Audit Log
            </h2>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-slate-50">
                  <tr>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">API</th>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">Page</th>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">Result</th>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">Failover</th>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">Tokens</th>
                    <th scope="col" className="px-3 py-2 text-left font-semibold text-slate-700">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {status.recent_logs.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-3 py-6 text-center text-slate-500">
                        No API calls recorded yet.
                      </td>
                    </tr>
                  ) : (
                    status.recent_logs.map((log) => (
                      <tr key={log.id}>
                        <td className="px-3 py-2 font-semibold">API {log.api_id}</td>
                        <td className="px-3 py-2">{log.page_number ?? "-"}</td>
                        <td className="px-3 py-2">
                          {log.success ? "OK (200)" : `${log.error_type ?? "error"} (${log.status_code ?? "-"})`}
                        </td>
                        <td className="px-3 py-2">{log.failover_triggered ? "Yes" : "No"}</td>
                        <td className="px-3 py-2">{log.total_tokens}</td>
                        <td className="px-3 py-2">{log.latency_ms} ms</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
