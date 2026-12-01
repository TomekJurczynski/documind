"""Domain vocabulary shared by all layers."""

from enum import StrEnum


class DocType(StrEnum):
    """Kind of a business document; unknown until classification."""

    CONTRACT = "contract"
    INVOICE = "invoice"
    OFFER = "offer"
    OTHER = "other"


class DocumentStatus(StrEnum):
    """Processing state of a document."""

    PENDING = "pending"
    PROCESSED = "processed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
