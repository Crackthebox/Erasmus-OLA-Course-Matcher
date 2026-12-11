import pytest
from matcher import score_ects, score_level

def test_score_level_exact_match():
    assert score_level("Bachelor", "Bachelor") == 1.0
    assert score_level("Master", "Master") == 1.0

def test_score_level_case_and_whitespace():
    assert score_level("Bachelor","BAchelOr")==1.0

def test_score_level_mismatch():
    assert score_level("Bachelor", "Master") == 0.0

def test_score_ects_exact_match():
    assert score_ects(5, 5) == 1.0


def test_score_ects_partial_and_symmetric():
    assert score_ects(5, 6) == pytest.approx(5 / 6)
    assert score_ects(6, 5) == pytest.approx(5 / 6)


def test_score_ects_invalid_values():
    with pytest.raises(ValueError):
        score_ects(0, 5)
    with pytest.raises(ValueError):
        score_ects(5, -2)