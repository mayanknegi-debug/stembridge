from app.services.math_converter import convert_and_verify_math


def test_valid_latex_to_mathml():
    res = convert_and_verify_math(r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", display_mode="block")
    assert res.structural_valid is True
    assert res.is_uncertain is False
    assert "<math" in res.mathml
    assert "<mfrac>" in res.mathml
    assert res.confidence >= 0.9


def test_unbalanced_braces_flags_uncertain():
    res = convert_and_verify_math(r"\frac{a+b}{c", display_mode="block")
    assert res.structural_valid is False
    assert res.is_uncertain is True
    assert any("braces" in r.lower() for r in res.uncertainty_reasons)


def test_ai_uncertain_flag_is_preserved():
    res = convert_and_verify_math(
        r"x_1 + y_2",
        display_mode="inline",
        ai_uncertain=True,
        ai_uncertainty_note="Subscript 2 is smudged in scan.",
    )
    assert res.is_uncertain is True
    assert "Subscript 2 is smudged in scan." in res.uncertainty_reasons
