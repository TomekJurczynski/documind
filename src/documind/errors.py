"""Domain errors shared by all layers; none of them knows about HTTP."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """Machine-readable error codes."""

    NOT_FOUND = "not_found"
    INVALID_INPUT = "invalid_input"
    EXTRACTION_FAILED = "extraction_failed"
    VALIDATION_FAILED = "validation_failed"
    LLM_UNAVAILABLE = "llm_unavailable"
    INTERNAL = "internal"


class DocuMindError(Exception):
    """Base class for all errors raised by DocuMind."""

    def __init__(self, code: ErrorCode, detail: str) -> None:
        """Create an error.

        Args:
            code: Error code used by callers to decide how to react.
            detail: Human-readable description, without document content.
        """
        super().__init__(detail)
        self.code = code
        self.detail = detail


class ExtractionError(DocuMindError):
    """Data could not be extracted from a document."""

    def __init__(self, detail: str, code: ErrorCode = ErrorCode.EXTRACTION_FAILED) -> None:
        super().__init__(code, detail)


class ValidationFailed(DocuMindError):
    """Extracted or incoming data did not pass validation."""

    def __init__(self, detail: str, code: ErrorCode = ErrorCode.VALIDATION_FAILED) -> None:
        super().__init__(code, detail)


class LLMUnavailable(DocuMindError):
    """The language model could not be reached or kept failing."""

    def __init__(self, detail: str, code: ErrorCode = ErrorCode.LLM_UNAVAILABLE) -> None:
        super().__init__(code, detail)


class NotFound(DocuMindError):
    """The requested object does not exist."""

    def __init__(self, detail: str, code: ErrorCode = ErrorCode.NOT_FOUND) -> None:
        super().__init__(code, detail)
