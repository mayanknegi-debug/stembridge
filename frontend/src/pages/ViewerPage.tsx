import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, Download, ExternalLink } from "lucide-react";
import { api } from "../api/client";
import type { DocumentJobDetail, DocumentJobSummary } from "../types";

export function ViewerPage() {
  const { jobId } = useParams<{ jobId?: string }>();
  const [jobs, setJobs] = useState<DocumentJobSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>(jobId ?? "");
  const [doc, setDoc] = useState<DocumentJobDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (jobId) setSelectedId(jobId);
  }, [jobId]);

  useEffect(() => {
    api
      .listDocuments()
      .then((list) => {
        const completed = list.filter(
          (j) => j.status === "completed" || j.status === "completed_with_warnings"
        );
        setJobs(completed);
        if (!selectedId && completed.length > 0) {
          setSelectedId(completed[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load documents."));
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    api
      .getDocument(selectedId)
      .then((d) => {
        setDoc(d);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load document."));
  }, [selectedId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900">Accessible Document Viewer</h1>
          <p className="mt-1 text-slate-700">
            Semantic HTML5 with MathML, preserved original extractions, and clearly flagged uncertain expressions.
          </p>
        </div>

        {jobs.length > 0 && (
          <div>
            <label htmlFor="viewer-doc-select" className="block text-xs font-semibold text-slate-700 mb-1">
              Select Converted Document
            </label>
            <select
              id="viewer-doc-select"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.document_title}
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

      {!doc ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center">
          <p className="text-slate-700">No completed accessible documents available yet.</p>
          <Link
            to="/upload"
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800"
          >
            Upload a PDF
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <section className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">{doc.document_title}</h2>
              <p className="text-sm text-slate-600 mt-1">
                {doc.total_pages} page(s) &middot; {doc.math_regions_count} math region(s) &middot;{" "}
                {doc.uncertain_count} uncertain expression(s)
              </p>
            </div>

            <div className="flex flex-wrap gap-3">
              <a
                href={`/api/documents/${doc.id}/html?download=true`}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-800"
              >
                <Download className="w-4 h-4" aria-hidden="true" />
                <span>Download Accessible HTML</span>
              </a>
              <a
                href={`/api/documents/${doc.id}/html`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-100"
              >
                <ExternalLink className="w-4 h-4" aria-hidden="true" />
                <span>Open Standalone HTML</span>
              </a>
            </div>
          </section>

          {doc.math_regions.length > 0 && (
            <section aria-labelledby="math-regions-heading" className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
              <h2 id="math-regions-heading" className="text-lg font-bold text-slate-900">
                Extracted Mathematical Expressions &amp; Uncertainty Review
              </h2>
              <div className="space-y-4">
                {doc.math_regions.map((region) => (
                  <article
                    key={region.id}
                    className={`rounded-xl border p-4 ${
                      region.is_uncertain
                        ? "border-amber-400 bg-amber-50"
                        : "border-slate-200 bg-slate-50"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <span className="text-xs font-bold uppercase tracking-wide text-slate-700">
                        Page {region.page_number} &middot; Region #{region.region_order} ({region.display_mode})
                      </span>
                      {region.is_uncertain ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-amber-900 bg-amber-200 px-2.5 py-0.5 rounded-full">
                          <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
                          Uncertain ({Math.round(region.confidence * 100)}% confidence)
                        </span>
                      ) : (
                        <span className="text-xs font-semibold text-emerald-800 bg-emerald-100 px-2.5 py-0.5 rounded-full">
                          Verified ({Math.round(region.confidence * 100)}%)
                        </span>
                      )}
                    </div>

                    {region.mathml && (
                      <div
                        className="my-3 p-3 bg-white rounded-lg border border-slate-200 overflow-x-auto"
                        dangerouslySetInnerHTML={{ __html: region.mathml }}
                      />
                    )}

                    <dl className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs mt-2">
                      <div className="bg-white p-2.5 rounded border border-slate-200">
                        <dt className="font-semibold text-slate-700">Original Extracted Content</dt>
                        <dd className="mt-1 font-mono text-slate-900 break-words">
                          {region.original_extracted_text || "Not present in digital layer"}
                        </dd>
                      </div>
                      <div className="bg-white p-2.5 rounded border border-slate-200">
                        <dt className="font-semibold text-slate-700">AI Interpretation (LaTeX)</dt>
                        <dd className="mt-1 font-mono text-slate-900 break-words">
                          {region.ai_latex || "None"}
                        </dd>
                      </div>
                    </dl>

                    {region.uncertainty_reasons.length > 0 && (
                      <ul className="mt-2 list-disc pl-5 text-xs text-amber-950 space-y-0.5">
                        {region.uncertainty_reasons.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    )}
                  </article>
                ))}
              </div>
            </section>
          )}

          {doc.accessible_html && (
            <section aria-labelledby="rendered-html-heading" className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
              <h2 id="rendered-html-heading" className="text-lg font-bold text-slate-900">
                Standalone Accessible HTML Preview
              </h2>
              <iframe
                title={`Accessible preview of ${doc.document_title}`}
                srcDoc={doc.accessible_html}
                className="w-full h-[540px] rounded-xl border border-slate-300 bg-white"
              />
            </section>
          )}
        </div>
      )}
    </div>
  );
}
