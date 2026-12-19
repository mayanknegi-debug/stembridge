import React, { useEffect, useState } from "react";
import { CheckCircle2, Save } from "lucide-react";
import { api } from "../api/client";
import type { RuntimeSettings } from "../types";

export function SettingsPage() {
  const [settings, setSettings] = useState<RuntimeSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getSettings()
      .then(setSettings)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load settings."));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      const updated = await api.updateSettings({
        ai_primary_api: settings.ai_primary_api,
        ai_failover_enabled: settings.ai_failover_enabled,
        free_quota_only: settings.free_quota_only,
        auto_delete_temp_files: settings.auto_delete_temp_files,
        temp_file_ttl_minutes: settings.temp_file_ttl_minutes,
      });
      setSettings(updated);
      setSavedMsg("Settings saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">Settings</h1>
        <p className="mt-1 text-slate-700">
          Configure failover behavior, free-quota protection, and temporary file retention. API keys are managed
          exclusively in backend <code className="bg-slate-100 px-1 rounded">.env</code> variables.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900">
          {error}
        </div>
      )}

      {savedMsg && (
        <div
          role="status"
          className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-emerald-900 flex items-center gap-2"
        >
          <CheckCircle2 className="w-5 h-5" aria-hidden="true" />
          <span>{savedMsg}</span>
        </div>
      )}

      {settings && (
        <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div>
            <label htmlFor="primary-api" className="block text-sm font-semibold text-slate-900">
              Primary AI API
            </label>
            <select
              id="primary-api"
              value={settings.ai_primary_api}
              onChange={(e) =>
                setSettings({ ...settings, ai_primary_api: Number(e.target.value) === 2 ? 2 : 1 })
              }
              className="mt-1.5 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
            >
              <option value={1}>
                API 1 ({settings.api_1_model}) — {settings.api_1_configured ? "Configured" : "Not configured"}
              </option>
              <option value={2}>
                API 2 ({settings.api_2_model}) — {settings.api_2_configured ? "Configured" : "Not configured"}
              </option>
            </select>
          </div>

          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.ai_failover_enabled}
              onChange={(e) => setSettings({ ...settings, ai_failover_enabled: e.target.checked })}
              className="mt-1 h-4 w-4 rounded border-slate-400 text-blue-700"
            />
            <span className="text-sm text-slate-900">
              <strong className="block">Enable Automatic Failover (API 1 ↔ API 2)</strong>
              <span className="text-slate-600 text-xs">
                Automatically falls back to the secondary Qwen-VL-OCR provider on outages, timeouts, rate limits, or quota exhaustion.
              </span>
            </span>
          </label>

          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.free_quota_only}
              onChange={(e) => setSettings({ ...settings, free_quota_only: e.target.checked })}
              className="mt-1 h-4 w-4 rounded border-slate-400 text-blue-700"
            />
            <span className="text-sm text-slate-900">
              <strong className="block">Free-Quota-Only Mode</strong>
              <span className="text-slate-600 text-xs">
                Never sends requests to any API marked as paid or beyond its configured free token limit.
              </span>
            </span>
          </label>

          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.auto_delete_temp_files}
              onChange={(e) => setSettings({ ...settings, auto_delete_temp_files: e.target.checked })}
              className="mt-1 h-4 w-4 rounded border-slate-400 text-blue-700"
            />
            <span className="text-sm text-slate-900">
              <strong className="block">Automatically Delete Temporary Page Images</strong>
              <span className="text-slate-600 text-xs">
                Removes rendered PNGs immediately after job completion and purges expired temp files.
              </span>
            </span>
          </label>

          <div>
            <label htmlFor="ttl-minutes" className="block text-sm font-semibold text-slate-900">
              Temporary File TTL (minutes)
            </label>
            <input
              id="ttl-minutes"
              type="number"
              min={1}
              max={1440}
              value={settings.temp_file_ttl_minutes}
              onChange={(e) =>
                setSettings({ ...settings, temp_file_ttl_minutes: Math.max(1, Number(e.target.value) || 60) })
              }
              className="mt-1.5 block w-40 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
          >
            <Save className="w-4 h-4" aria-hidden="true" />
            <span>{saving ? "Saving..." : "Save Settings"}</span>
          </button>
        </form>
      )}
    </div>
  );
}
