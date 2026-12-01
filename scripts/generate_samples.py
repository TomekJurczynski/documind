"""Generate the fictitious sample documents, expected values and eval questions.

Usage: uv run python scripts/generate_samples.py --seed 42
"""

import argparse
from datetime import date
from pathlib import Path

from samples.dataset import build_documents, write_expected, write_questions

DEFAULT_OUT = Path(__file__).parents[1] / "evals" / "golden"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--today",
        type=date.fromisoformat,
        # Local date on purpose: due dates are relative to the user's calendar.
        default=date.today(),  # noqa: DTZ011
        help="reference date for due dates, YYYY-MM-DD",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    documents = build_documents(args.seed, args.today)
    path = write_expected(documents, args.out)
    write_questions(documents, args.today, args.out)
    print(f"{len(documents)} documents described in {path}, questions next to it")


if __name__ == "__main__":
    main()
