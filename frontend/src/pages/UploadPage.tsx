import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, FileUp, Lock } from "lucide-react";
import { api } from "../api/client";
import type { RuntimeSettings } from "../types";

export function UploadPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [permissionConfirmed, setPermissionConfirmed] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [limits, setLimits] = useState<RuntimeSettings | null>(null);

  useEffect(() => {
    api.getSettings().then(setLimits).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!file) {
      setError("Please select a PDF file to upload.");
      return;
    }
    if (!permissionConfirmed) {
      setError("You must confirm permission to upload and process this document.");
      return;
    }

    setSubmitting(true);
    try {
      const job = await api.uploadPdf(file, title, permissionConfirmed);
      navigate(`/dashboard/${job.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">Upload Mathematics PDF</h1>
        <p className="mt-2 text-slate-700">
          Upload a scanned or digital mathematics PDF to convert it into accessible, screen-reader-friendly HTML.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-300 bg-red-50 p-4 text-red-900 flex items-start gap-3"
        >
          <AlertCircle className="w-5 h-5 mt-0.5 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">Upload Error</p>
            <p className="text-sm mt-0.5">{error}</p>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6 shadow-sm">
        <div>
          <label htmlFor="pdf-file" className="block text-sm font-semibold text-slate-900">
            PDF Document <span className="text-red-700">*</span>
          </label>
          <input
            id="pdf-file"
            type="file"
            accept=".pdf,application/pdf"
            required
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="mt-2 block w-full text-sm text-slate-700 file:mr-4 file:py-2.5 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-800 hover:file:bg-blue-100 border border-slate-300 rounded-lg p-1.5"
          />
          <p className="mt-1.5 text-xs text-slate-600">
            Maximum file size: {limits?.max_upload_size_mb ?? 25} MB &middot; Maximum pages:{" "}
            {limits?.max_pdf_pages ?? 50}. Embedded PDF scripts are never executed.
          </p>
        </div>

        <div>
          <label htmlFor="doc-title" className="block text-sm font-semibold text-slate-900">
            Document Title (optional)
          </label>
          <input
            id="doc-title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Linear Algebra Midterm Review"
            className="mt-2 block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-slate-900 placeholder:text-slate-400"
          />
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Lock className="w-4 h-4 text-blue-700" aria-hidden="true" />
            <span>Document Processing Privacy Policy</span>
          </div>
          <p className="text-xs text-slate-700 leading-relaxed">
            Uploaded PDFs are validated locally and page images are sent only to your configured Qwen-VL-OCR
            provider(s) for mathematical recognition. Temporary rendered images are automatically deleted after
            processing when auto-cleanup is enabled. Do not upload student documents without appropriate permission.
          </p>
          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={permissionConfirmed}
              onChange={(e) => setPermissionConfirmed(e.target.checked)}
              className="mt-1 h-4 w-4 rounded border-slate-400 text-blue-700"
              required
            />
            <span className="text-sm font-medium text-slate-900">
              I confirm that I have appropriate permission to upload and process this document.
            </span>
          </label>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-blue-700 px-5 py-3 text-base font-semibold text-white hover:bg-blue-800 disabled:opacity-60 transition-colors"
        >
          <FileUp className="w-5 h-5" aria-hidden="true" />
          <span>{submitting ? "Validating & Uploading..." : "Start Accessible Conversion"}</span>
        </button>
      </form>
    </div>
  );
}
