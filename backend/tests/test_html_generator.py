from app.services.html_generator import generate_accessible_html


def test_accessible_html_structure_and_uncertain_preservation():
    html_out = generate_accessible_html(
        document_title="Calculus Lecture 1",
        pages_data=[
            {
                "page_number": 1,
                "page_type": "scanned",
                "original_extracted_text": "Integral of x^2 dx",
                "blocks": [
                    {"type": "heading", "content": "Section 1: Integrals"},
                    {
                        "type": "math_block",
                        "content": "int x^2 dx",
                        "latex": r"\int x^2 \, dx",
                        "mathml": '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block"><mo>&#x222B;</mo><msup><mi>x</mi><mn>2</mn></msup><mi>d</mi><mi>x</mi></math>',
                        "is_uncertain": True,
                        "uncertainty_reasons": ["Lower limit of integration is faint."],
                        "original_extracted_text": "Integral of x^2 dx",
                    },
                ],
            }
        ],
        total_uncertain=1,
        failover_occurred=True,
    )

    assert "<!DOCTYPE html>" in html_out
    assert 'href="#main-content"' in html_out
    assert 'role="doc-pagebreak"' in html_out
    assert "<h1>Calculus Lecture 1</h1>" in html_out
    assert "<h3>Section 1: Integrals</h3>" in html_out
    assert 'alttext="\\int x^2 \\, dx"' in html_out
    assert "Uncertain Mathematical Expression" in html_out
    assert "Original Extracted Content:" in html_out
    assert "AI Interpretation (LaTeX):" in html_out
    assert "Secondary Qwen-VL-OCR failover was used" in html_out
