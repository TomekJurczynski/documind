"""What a sample document looks like: page texts plus the values to be extracted."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel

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


class SampleDocument(BaseModel):
    """One file of the sample set; `pages` become the pages of the PDF."""

    file: str
    doc_type: DocType
    pages: list[str]
    data: InvoiceFields | None
    expect_review: bool = False

    def expected_line(self) -> str:
        """Render the line of expected.jsonl, without the page texts."""
        return self.model_dump_json(include={"file", "doc_type", "data", "expect_review"})
