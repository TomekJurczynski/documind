import json
from datetime import date
from pathlib import Path

from generate_samples import main

FILES = ("expected.jsonl", "questions_rag.jsonl", "questions_agent.jsonl")


def run(out: Path, seed: int = 42, today: str = "2026-12-01") -> bytes:
    main(["--seed", str(seed), "--today", today, "--out", str(out)])
    return (out / "expected.jsonl").read_bytes()


def rows_of(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_same_seed_and_date_give_identical_files(tmp_path: Path) -> None:
    run(tmp_path / "a")
    run(tmp_path / "b")

    for name in FILES:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_seed_and_date_change_the_data(tmp_path: Path) -> None:
    base = run(tmp_path / "a")

    assert run(tmp_path / "b", seed=7) != base
    assert run(tmp_path / "c", today="2027-03-01") != base


def test_expected_jsonl_format(tmp_path: Path) -> None:
    lines = run(tmp_path).decode("utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    first = rows[0]

    assert list(first) == ["file", "doc_type", "data", "expect_review", "is_scan"]
    assert first["doc_type"] == "invoice"
    assert isinstance(first["data"]["gross"], str)
    assert isinstance(first["data"]["paid"], bool)
    assert date.fromisoformat(first["data"]["issue_date"])
    assert len(rows) == 40
    assert sum(row["is_scan"] is True for row in rows) == 2
    assert all(isinstance(row["is_scan"], bool) for row in rows)


def test_question_files_format(tmp_path: Path) -> None:
    run(tmp_path)
    rag = rows_of(tmp_path / "questions_rag.jsonl")
    agent = rows_of(tmp_path / "questions_agent.jsonl")

    assert (len(rag), len(agent)) == (15, 10)
    assert all(list(row) == ["question", "expected_file", "expected_page"] for row in rag)
    assert all(list(row) == ["question", "expected_answer", "match", "today"] for row in agent)
    assert {row["today"] for row in agent} == {"2026-12-01"}
    assert {row["match"] for row in agent} == {"number", "list"}
