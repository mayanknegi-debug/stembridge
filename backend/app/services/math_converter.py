import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from latex2mathml.converter import convert as latex_to_mathml


@dataclass
class MathConversionResult:
    latex: str
    mathml: str
    structural_valid: bool
    is_uncertain: bool
    confidence: float
    uncertainty_reasons: list[str]


_SUSPICIOUS_TOKENS = re.compile(r"(\?\?+|□|\\unknown|\[unclear\]|\[illegible\])", re.IGNORECASE)


def _check_balanced_braces(latex: str) -> bool:
    depth = 0
    escaped = False
    for ch in latex:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _validate_mathml_xml(mathml: str) -> bool:
    if not mathml.strip():
        return False
    try:
        root = ET.fromstring(mathml)
        return root.tag.endswith("math")
    except ET.ParseError:
        return False


def convert_and_verify_math(
    latex: str,
    display_mode: str = "block",
    ai_uncertain: bool = False,
    ai_uncertainty_note: str = "",
    original_extracted_text: str = "",
) -> MathConversionResult:
    """Stages 7-9: Convert LaTeX to MathML, verify structure, and detect uncertainty."""
    cleaned_latex = latex.strip().strip("$").strip()
    reasons: list[str] = []
    confidence = 0.95

    if ai_uncertain:
        reasons.append(ai_uncertainty_note.strip() or "AI OCR flagged this expression as visually ambiguous.")
        confidence -= 0.35

    if not cleaned_latex:
        reasons.append("Empty LaTeX output; original extracted text preserved for manual verification.")
        return MathConversionResult(
            latex="",
            mathml="",
            structural_valid=False,
            is_uncertain=True,
            confidence=0.2,
            uncertainty_reasons=reasons,
        )

    if _SUSPICIOUS_TOKENS.search(cleaned_latex):
        reasons.append("Expression contains illegible or placeholder tokens.")
        confidence -= 0.3

    braces_ok = _check_balanced_braces(cleaned_latex)
    if not braces_ok:
        reasons.append("Unbalanced curly braces in recognized LaTeX.")
        confidence -= 0.3

    mathml = ""
    mathml_ok = False
    try:
        display_attr = "block" if display_mode == "block" else "inline"
        mathml = latex_to_mathml(cleaned_latex, display=display_attr)
        mathml_ok = _validate_mathml_xml(mathml)
        if not mathml_ok:
            reasons.append("Generated MathML failed XML structural validation.")
            confidence -= 0.3
    except Exception as exc:
        reasons.append(f"LaTeX-to-MathML conversion failed ({type(exc).__name__}).")
        confidence -= 0.35

    if original_extracted_text and len(original_extracted_text.strip()) > 3:
        # Check if digits in original digital text are completely missing in AI LaTeX
        orig_digits = set(re.findall(r"\d+", original_extracted_text))
        latex_digits = set(re.findall(r"\d+", cleaned_latex))
        if orig_digits and not orig_digits.issubset(latex_digits):
            reasons.append("Numeric values in original PDF text differ from AI LaTeX interpretation.")
            confidence -= 0.2

    structural_valid = braces_ok and mathml_ok
    is_uncertain = bool(reasons) or not structural_valid
    confidence = max(0.05, min(1.0, round(confidence, 2)))

    return MathConversionResult(
        latex=cleaned_latex,
        mathml=mathml,
        structural_valid=structural_valid,
        is_uncertain=is_uncertain,
        confidence=confidence,
        uncertainty_reasons=reasons,
    )
