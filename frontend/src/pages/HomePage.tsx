import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, FileUp, ShieldAlert, ShieldCheck } from "lucide-react";

export function HomePage() {
  return (
    <div className="space-y-8">
      <section aria-labelledby="home-hero-heading" className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-10 shadow-sm">
        <h1 id="home-hero-heading" className="text-3xl sm:text-4xl font-bold text-slate-900 tracking-tight">
          Convert Scanned Mathematics PDFs into Screen-Reader-Friendly HTML
        </h1>
        <p className="mt-4 text-lg text-slate-700 max-w-3xl leading-relaxed">
          STEMBridge helps blind and low-vision students read mathematics independently. It extracts digital text,
          recognizes equations with Qwen-VL-OCR, converts LaTeX to semantic MathML for MathCAT and NVDA, and clearly
          flags uncertain interpretations without silently replacing original content.
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-5 py-3 text-base font-semibold text-white hover:bg-blue-800 transition-colors"
          >
            <FileUp className="w-5 h-5" aria-hidden="true" />
            <span>Upload a Mathematics PDF</span>
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
          <Link
            to="/viewer"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-base font-semibold text-slate-800 hover:bg-slate-100 transition-colors"
          >
            <BookOpen className="w-5 h-5" aria-hidden="true" />
            <span>Open Accessible Viewer</span>
          </Link>
          <Link
            to="/api-status"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-base font-semibold text-slate-800 hover:bg-slate-100 transition-colors"
          >
            <ShieldCheck className="w-5 h-5" aria-hidden="true" />
            <span>View API Status &amp; Quota</span>
          </Link>
        </div>
      </section>

      <section aria-labelledby="features-heading" className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <h2 id="features-heading" className="sr-only">Key Capabilities</h2>

        <article className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="text-lg font-bold text-slate-900">1. Semantic MathML &amp; Navigation</h3>
          <p className="mt-2 text-sm text-slate-700 leading-relaxed">
            Outputs structured HTML5 with proper heading hierarchy, page-break landmarks, MathML with{" "}
            <code className="bg-slate-100 px-1 rounded">alttext</code>, and MathCAT/NVDA-compatible markup.
          </p>
        </article>

        <article className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-700" aria-hidden="true" />
            <span>2. Honest Uncertainty Detection</span>
          </h3>
          <p className="mt-2 text-sm text-slate-700 leading-relaxed">
            Ambiguous scans or structurally invalid LaTeX are explicitly flagged. Both the original extracted text
            and the AI interpretation are preserved side-by-side.
          </p>
        </article>

        <article className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="text-lg font-bold text-slate-900">3. Strict Two-API Failover</h3>
          <p className="mt-2 text-sm text-slate-700 leading-relaxed">
            Uses Primary Qwen-VL-OCR (API 1) and Secondary Qwen-VL-OCR (API 2) with automatic failover,{" "}
            <code className="bg-slate-100 px-1 rounded">Retry-After</code> respect, free-quota-only protection, and
            job pause/resume.
          </p>
        </article>
      </section>
    </div>
  );
}
