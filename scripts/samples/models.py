"""What a sample document looks like: page texts plus the values to be extracted."""

from datetime import date
from decimal import Decimal
from typing import Literal, Self

from pydantic import BaseModel, model_validator

from documind.schemas.domain import DocType


class InvoiceFields(BaseModel):
    """Expected extraction result for an invoice."""

    number: str
    seller_name: str
    seller_nip: str | None
    buyer_nip: str | None
    issue_date: date
    due_date: date | None
    net: Decimal
    vat: Decimal
    gross: Decimal
    currency: str
    paid: bool


class ContractFields(BaseModel):
    """Expected extraction result for a contract or an annex."""

    counterparty: str
    counterparty_nip: str | None
    subject: str | None
    start_date: date | None
    end_date: date | None
    notice_period_days: int | None
    auto_renewal: bool
    value: Decimal | None
    currency: str


class SampleDocument(BaseModel):
    """One file of the sample set; `pages` become the pages of the PDF."""

    file: str
    doc_type: DocType
    pages: list[str]
    data: InvoiceFields | ContractFields | None
    expect_review: bool = False
    is_scan: bool = False  # rendered as page images, without a text layer

    def expected_line(self) -> str:
        """Render the line of expected.jsonl, without the page texts."""
        return self.model_dump_json(
            include={"file", "doc_type", "data", "expect_review", "is_scan"}
        )


class RagQuestion(BaseModel):
    """One line of questions_rag.jsonl."""

    question: str
    expected_file: str
    expected_page: int


class AgentQuestion(BaseModel):
    """One line of questions_agent.jsonl."""

    question: str
    expected_answer: str | list[str]
    match: Literal["number", "list"]
    today: date  # the answer holds for this date; the eval passes it to the agent

    @model_validator(mode="after")
    def answer_has_the_shape_of_match(self) -> Self:
        if isinstance(self.expected_answer, list) != (self.match == "list"):
            raise ValueError("expected_answer must be a list exactly when match is 'list'")
        return self
