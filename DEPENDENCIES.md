# Open-Source Dependencies & Licence Review

All external repositories listed in the project requirements were evaluated for **licence compatibility, maintenance status, CPU-only compatibility, and Python/Node integration**:

| Dependency | Repository | Licence | Status & Integration Decision |
| :--- | :--- | :--- | :--- |
| **PyMuPDF** (`pymupdf`) | `pymupdf/PyMuPDF` | **AGPL-3.0** (or commercial) | **Integrated** (`backend/app/services/pdf_inspector.py`). Actively maintained, fast CPU PDF inspection, text extraction, and page PNG rendering. *Licence note*: AGPL-3.0 requires source disclosure if distributed as a network service unless a commercial licence is obtained. |
| **latex2mathml** | `roniemartinez/latex2mathml` | **MIT** | **Integrated** (`backend/app/services/math_converter.py`). Lightweight pure-Python LaTeX-to-MathML converter, ideal for CPU local dev. |
| **PaddleOCR** | `PaddlePaddle/PaddleOCR` | **Apache-2.0** | **Optional Lazy Adapter** (`backend/app/services/ocr_adapters.py`, `backend/requirements-ocr.txt`). Pulls in `paddlepaddle` (~1 GB+); kept optional so CPU-only local development stays fast without forcing large model downloads. |
| **Docling** | `docling-project/docling` | **MIT** | **Optional Lazy Adapter** (`backend/app/services/ocr_adapters.py`, `backend/requirements-ocr.txt`). Pulls in PyTorch (~2 GB+); kept optional to avoid unnecessary large local model loads on CPU-only setups. |
| **MathJax** | `MathJax/MathJax` | **Apache-2.0** | **Compatible / Documented**. Generated HTML uses native standard Presentation MathML (`<math xmlns="http://www.w3.org/1998/Math/MathML">`) with `alttext`, which modern browsers render natively and MathJax can optionally enhance. |
| **MathCAT** | `NSoiffer/MathCAT` | **MIT** | **NVDA Add-on / Output Target**. No prebuilt `libmathcat` wheel was found on PyPI for Windows Python 3.11 during environment checks. STEMBridge outputs MathCAT-compatible Presentation MathML (`<math>` + `alttext`) for testing with the NVDA MathCAT add-on. |
| **axe-core** (`@axe-core/playwright`) | `dequelabs/axe-core` | **MPL-2.0** | **Integrated** (`frontend/tests/e2e/accessibility.spec.ts`). Automated WCAG 2.1 AA accessibility scanning in Playwright. |
| **Playwright** (`@playwright/test`) | `microsoft/playwright` | **Apache-2.0** | **Integrated** (`frontend/tests/e2e/`). End-to-end UI and accessibility testing. |
