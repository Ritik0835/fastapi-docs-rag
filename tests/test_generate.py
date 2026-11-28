# Tests for prompt building and citation checks; no API calls.

from src.generate import build_passages, check_citations, is_refusal


def test_citation_check_accepts_valid_numbers():
    result = check_citations("FastAPI supports this [1] and that [2].", 5)
    assert result["ok"] is True
    assert result["invalid"] == []


def test_citation_check_rejects_out_of_range_number():
    result = check_citations("This is claimed [9].", 5)
    assert result["ok"] is False
    assert result["invalid"] == [9]


def test_citation_check_rejects_answer_without_citations():
    assert check_citations("No sources here.", 5)["ok"] is False


def test_refusal_detected_only_when_exact():
    assert is_refusal("I couldn't find this in the FastAPI docs.")
    assert not is_refusal("I couldn't find this in the FastAPI docs. See [1].")


def test_passages_are_numbered_with_source_and_heading():
    chunks = [{"source_path": "a.md", "heading_path": "A > B", "text": "Hello."}]
    text = build_passages(chunks)
    assert text.startswith("[1] (source: a.md, section: A > B)")
