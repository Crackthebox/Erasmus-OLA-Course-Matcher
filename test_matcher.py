import pytest
from matcher import (
    score_content,
    score_ects,
    score_level,
    score_outcomes,
    score_text_similarity,
    rank_matches,
    score_course_pair,
)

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

def test_text_similarity_identical():
    text = "Relational databases, SQL queries, normalization, and transactions."
    result = score_text_similarity(text, text)
    assert isinstance(result, float)
    assert result == pytest.approx(1.0)


def test_text_similarity_completely_unrelated():
    cs_text = "Operating systems, process scheduling, memory management, and threads."
    art_text = "Renaissance painting, sculpture techniques, and medieval architecture."
    assert score_text_similarity(cs_text, art_text) == 0.0


def test_text_similarity_relative_ranking():
    home_desc = "Design relational schemas, write complex SQL queries, and optimize indexes."
    related_host = "Database systems covering relational modeling, SQL, indexing, and ACID transactions."
    unrelated_host = "Linear algebra, eigenvalues, vector spaces, and matrix decomposition."

    sim_related = score_text_similarity(home_desc, related_host)
    sim_unrelated = score_text_similarity(home_desc, unrelated_host)

    assert sim_related > sim_unrelated
    assert 0.0 < sim_related < 1.0


def test_text_similarity_edge_cases():
    valid_text = "Algorithms and data structures in Python."
    assert score_text_similarity("", valid_text) == 0.0
    assert score_text_similarity(valid_text, "   ") == 0.0
    assert score_text_similarity("the and of is", "to for with on") == 0.0


def test_content_and_outcomes_wrappers():
    desc_a = "Introduction to computer networks, TCP/IP, routing protocols, and sockets."
    desc_b = "Computer networking fundamentals including TCP/IP, HTTP, and packet routing."
    outcomes_a = "Students can implement client-server socket applications and analyze network traffic."
    outcomes_b = "Ability to build networked socket programs and inspect TCP/IP packets."

    assert score_content(desc_a, desc_b) > 0.0
    assert score_outcomes(outcomes_a, outcomes_b) > 0.0