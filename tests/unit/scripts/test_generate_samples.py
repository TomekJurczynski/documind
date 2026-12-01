import json
from datetime import date
from pathlib import Path

from generate_samples import main


def run(out: Path, seed: int = 42, today: str = "2026-12-01") -> bytes:
    main(["--seed", str(seed), "--today", today, "--out", str(out)])
    return (out / "expected.jsonl").read_bytes()


def test_same_seed_and_date_give_identical_files(tmp_path: Path) -> None:
    assert run(tmp_path / "a") == run(tmp_path / "b")


def test_seed_and_date_change_the_data(tmp_path: Path) -> None:
    base = run(tmp_path / "a")

    assert run(tmp_path / "b", seed=7) != base
    assert run(tmp_path / "c", today="2027-03-01") != base


def test_expected_jsonl_format(tmp_path: Path) -> None:
    lines = run(tmp_path).decode("utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    first = rows[0]

    assert list(first) == ["file", "doc_type", "data", "expect_review"]
    assert first["doc_type"] == "invoice"
    assert isinstance(first["data"]["gross"], str)
    assert isinstance(first["data"]["paid"], bool)
    assert date.fromisoformat(first["data"]["issue_date"])
