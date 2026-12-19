import importlib.util
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LocalOcrResult:
    text: str
    engine_used: str
    warnings: list[str]


_MATH_HINT_PATTERN = re.compile(
    r"([=+\-*/^_∑∏∫√∞≤≥≠≈∈∉∀∃∂∇αβγδθλμπσφψω]|\\frac|\\sum|\\int|\\sqrt|\d+\s*[+\-*/=]\s*\d+)"
)


def is_docling_available() -> bool:
    return importlib.util.find_spec("docling") is not None


def is_paddleocr_available() -> bool:
    return importlib.util.find_spec("paddleocr") is not None


def run_local_ocr(
    image_path: Path,
    page_type: str,
    digital_text: str,
) -> LocalOcrResult:
    """Stage 4: Run local OCR on scanned/mixed pages if optional engines are installed.
    
    Avoids loading heavy GPU/LLM models on CPU-only dev unless installed and needed.
    """
    if page_type == "digital" and len(digital_text.strip()) >= 30:
        return LocalOcrResult(text=digital_text, engine_used="pymupdf", warnings=[])

    if is_paddleocr_available():
        try:
            from paddleocr import PaddleOCR  # type: ignore

            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            result = ocr.ocr(str(image_path), cls=True)
            lines: list[str] = []
            for block in result or []:
                for item in block or []:
                    if len(item) >= 2 and isinstance(item[1], (list, tuple)):
                        lines.append(str(item[1][0]))
            return LocalOcrResult(
                text="\n".join(lines).strip() or digital_text,
                engine_used="paddleocr",
                warnings=[],
            )
        except Exception as exc:
            return LocalOcrResult(
                text=digital_text,
                engine_used="pymupdf-fallback",
                warnings=[f"PaddleOCR failed on CPU ({type(exc).__name__}); using Qwen-VL-OCR directly."],
            )

    return LocalOcrResult(
        text=digital_text,
        engine_used="pymupdf+qwen-vl-ocr",
        warnings=[] if digital_text else ["No local OCR engine installed; relying on Qwen-VL-OCR."],
    )


def detect_math_regions_from_text(text: str) -> list[dict[str, str]]:
    """Stage 5: Identify candidate mathematical lines/regions from extracted text."""
    regions: list[dict[str, str]] = []
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        matches = _MATH_HINT_PATTERN.findall(cleaned)
        if matches:
            regions.append({"text": cleaned, "display_mode": "block" if len(cleaned) < 80 else "inline"})
    return regions
