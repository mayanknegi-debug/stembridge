import hashlib
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz


class PdfValidationError(ValueError):
    """Raised when an uploaded file fails security or structural PDF validation."""
    pass


@dataclass
class InspectedPage:
    page_number: int
    page_type: str  # digital | scanned | mixed
    original_extracted_text: str
    rendered_image_path: Path
    image_count: int
    warnings: list[str]


@dataclass
class PdfInspectionResult:
    title: str
    page_count: int
    sha256: str
    has_embedded_js: bool
    warnings: list[str]


def validate_pdf_bytes(data: bytes, max_size_mb: int) -> str:
    """Validate PDF magic header and size limit without executing embedded content."""
    if not data:
        raise PdfValidationError("Uploaded file is empty.")
    max_bytes = max_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PdfValidationError(f"File exceeds maximum allowed size of {max_size_mb} MB.")
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        raise PdfValidationError("Invalid file signature: expected a valid PDF (%PDF- header).")
    return hashlib.sha256(data).hexdigest()


def inspect_pdf_document(pdf_path: Path, max_pages: int, fallback_title: str) -> PdfInspectionResult:
    """Stage 2: Inspect PDF metadata, page count, and embedded-script warnings safely."""
    warnings: list[str] = []
    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        raise PdfValidationError(f"Could not parse PDF document: {type(exc).__name__}") from exc

    try:
        if doc.is_encrypted:
            raise PdfValidationError("Encrypted or password-protected PDFs are not supported.")
        page_count = doc.page_count
        if page_count <= 0:
            raise PdfValidationError("PDF contains zero pages.")
        if page_count > max_pages:
            raise PdfValidationError(f"PDF has {page_count} pages, exceeding the limit of {max_pages} pages.")

        # Check for embedded JavaScript / OpenAction without executing anything
        has_js = False
        try:
            catalog_xref = doc.pdf_catalog()
            catalog_str = doc.xref_object(catalog_xref)
            if "/JavaScript" in catalog_str or "/OpenAction" in catalog_str or "/AA" in catalog_str:
                has_js = True
                warnings.append(
                    "PDF contains embedded script/action dictionaries; STEMBridge ignores and never executes embedded PDF scripts."
                )
        except Exception:
            pass

        meta_title = (doc.metadata or {}).get("title") or ""
        title = meta_title.strip() or fallback_title
        sha256 = hashlib.sha256(pdf_path.read_bytes()).hexdigest()

        return PdfInspectionResult(
            title=title,
            page_count=page_count,
            sha256=sha256,
            has_embedded_js=has_js,
            warnings=warnings,
        )
    finally:
        doc.close()


def extract_and_render_pages(
    pdf_path: Path,
    temp_dir: Path,
    job_id: str,
    dpi: int = 150,
) -> list[InspectedPage]:
    """Stage 3: Extract digital text in reading order and render page PNGs for OCR/VLM."""
    job_temp = temp_dir / job_id
    job_temp.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    pages: list[InspectedPage] = []
    try:
        for idx in range(doc.page_count):
            page = doc.load_page(idx)
            page_num = idx + 1
            text = page.get_text("text", sort=True) or ""
            images = page.get_images(full=False)
            img_count = len(images)

            stripped_len = len(text.strip())
            if stripped_len < 30 and img_count > 0:
                page_type = "scanned"
            elif stripped_len >= 30 and img_count > 0:
                page_type = "mixed"
            elif stripped_len == 0:
                page_type = "scanned"
            else:
                page_type = "digital"

            pix = page.get_pixmap(dpi=dpi)
            img_path = job_temp / f"page_{page_num:04d}.png"
            pix.save(str(img_path))

            page_warnings: list[str] = []
            if page_type == "scanned":
                page_warnings.append("Page appears scanned or image-based; OCR/VLM recognition required.")

            pages.append(
                InspectedPage(
                    page_number=page_num,
                    page_type=page_type,
                    original_extracted_text=text.strip(),
                    rendered_image_path=img_path,
                    image_count=img_count,
                    warnings=page_warnings,
                )
            )
    finally:
        doc.close()

    return pages
