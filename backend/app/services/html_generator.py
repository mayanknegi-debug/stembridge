import html
import re
from typing import Any


def _inject_alttext(mathml: str, alttext: str) -> str:
    """Add alttext attribute to <math ...> root for screen-reader fallback."""
    if not mathml or "<math" not in mathml:
        return mathml
    escaped = html.escape(alttext, quote=True)
    if "alttext=" in mathml:
        return mathml
    return re.sub(r"<math\b", lambda _: f'<math alttext="{escaped}"', mathml, count=1)


def generate_accessible_html(
    document_title: str,
    pages_data: list[dict[str, Any]],
    total_uncertain: int,
    failover_occurred: bool,
) -> str:
    """Stage 10: Generate semantic, WCAG-oriented, MathCAT/NVDA-friendly HTML5."""
    escaped_title = html.escape(document_title)
    page_count = len(pages_data)

    nav_links = "\n".join(
        f'        <li><a href="#page-{p["page_number"]}">Page {p["page_number"]}</a></li>'
        for p in pages_data
    )

    sections_html: list[str] = []
    for page in pages_data:
        pnum = page["page_number"]
        ptype = html.escape(page.get("page_type", "digital"))
        orig_text = html.escape(page.get("original_extracted_text", "") or "")
        blocks = page.get("blocks", [])

        block_parts: list[str] = []
        for idx, blk in enumerate(blocks, start=1):
            btype = blk.get("type", "text")
            content = blk.get("content", "")
            latex = blk.get("latex", "")
            mathml = blk.get("mathml", "")
            is_uncertain = bool(blk.get("is_uncertain", False))
            reasons = blk.get("uncertainty_reasons", [])
            blk_orig = blk.get("original_extracted_text", "") or content

            if btype == "heading":
                block_parts.append(f"      <h3>{html.escape(content)}</h3>")
            elif btype in ("math_block", "math_inline") or latex or mathml:
                annotated_mathml = _inject_alttext(mathml, latex or content)
                if is_uncertain:
                    reason_items = "".join(
                        f"<li>{html.escape(r)}</li>" for r in (reasons or ["Uncertain interpretation."])
                    )
                    block_parts.append(
                        f"""      <aside class="uncertain-math" role="note" aria-label="Uncertain mathematical expression on page {pnum}, item {idx}">
        <p class="uncertain-badge"><strong>Uncertain Mathematical Expression (Verification Recommended)</strong></p>
        <div class="math-rendered">
          {annotated_mathml if annotated_mathml else f'<code>{html.escape(latex or content)}</code>'}
        </div>
        <dl class="comparison-list">
          <dt>Original Extracted Content:</dt>
          <dd><code>{html.escape(blk_orig or "Not available in digital layer")}</code></dd>
          <dt>AI Interpretation (LaTeX):</dt>
          <dd><code>{html.escape(latex or "None")}</code></dd>
          <dt>Uncertainty Reasons:</dt>
          <dd><ul>{reason_items}</ul></dd>
        </dl>
      </aside>"""
                    )
                else:
                    wrapper_tag = "div" if btype == "math_block" else "span"
                    block_parts.append(
                        f'      <{wrapper_tag} class="math-expression" data-latex="{html.escape(latex, quote=True)}">'
                        f"{annotated_mathml if annotated_mathml else html.escape(latex or content)}"
                        f"</{wrapper_tag}>"
                    )
            else:
                if content.strip():
                    block_parts.append(f"      <p>{html.escape(content)}</p>")

        if not block_parts and orig_text:
            block_parts.append(f"      <p>{orig_text}</p>")

        original_disclosure = ""
        if orig_text:
            original_disclosure = f"""      <details class="original-extract">
        <summary>Original Extracted PDF Text (Page {pnum})</summary>
        <pre>{orig_text}</pre>
      </details>"""

        sections_html.append(
            f"""    <section id="page-{pnum}" aria-labelledby="page-{pnum}-heading">
      <span role="doc-pagebreak" aria-label="Page {pnum} of {page_count}"></span>
      <h2 id="page-{pnum}-heading">Page {pnum} <span class="page-type">({ptype})</span></h2>
{chr(10).join(block_parts)}
{original_disclosure}
    </section>"""
        )

    failover_note = (
        "<p><strong>Processing Note:</strong> Secondary Qwen-VL-OCR failover was used during conversion.</p>"
        if failover_occurred
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escaped_title} — Accessible STEMBridge Output</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; line-height: 1.65; max-width: 52rem; margin: 0 auto; padding: 2rem 1.25rem; color: #111827; background: #ffffff; }}
    .skip-link {{ position: absolute; left: -9999px; top: auto; width: 1px; height: 1px; overflow: hidden; }}
    .skip-link:focus {{ position: static; width: auto; height: auto; padding: 0.5rem 1rem; background: #1d4ed8; color: #fff; display: inline-block; margin-bottom: 1rem; }}
    header {{ border-bottom: 2px solid #e5e7eb; padding-bottom: 1rem; margin-bottom: 1.5rem; }}
    nav ul {{ display: flex; flex-wrap: wrap; gap: 0.75rem; list-style: none; padding: 0; }}
    section {{ margin-bottom: 2.5rem; padding-bottom: 1.5rem; border-bottom: 1px solid #e5e7eb; }}
    .math-expression {{ margin: 1rem 0; overflow-x: auto; }}
    .uncertain-math {{ border-left: 4px solid #b45309; background: #fffbeb; padding: 1rem; margin: 1rem 0; border-radius: 0.25rem; }}
    .uncertain-badge {{ color: #92400e; margin-top: 0; }}
    .original-extract {{ margin-top: 1rem; background: #f9fafb; padding: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.25rem; }}
    pre {{ white-space: pre-wrap; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <a href="#main-content" class="skip-link">Skip to main content</a>
  <header>
    <h1>{escaped_title}</h1>
    <p>Converted by STEMBridge &middot; {page_count} page(s) &middot; {total_uncertain} uncertain expression(s) flagged</p>
    {failover_note}
  </header>
  <nav aria-label="Document pages">
    <h2>Page Navigation</h2>
    <ul>
{nav_links}
    </ul>
  </nav>
  <main id="main-content">
{chr(10).join(sections_html)}
  </main>
</body>
</html>
"""
