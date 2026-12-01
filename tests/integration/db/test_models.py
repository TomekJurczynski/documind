from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from documind.db.models import EMBEDDING_DIM, Chunk, Contract, Document, Invoice, LlmCall
from documind.schemas.domain import DocType, DocumentStatus

SHA = "a" * 64


async def add_document(session: AsyncSession, **values: Any) -> Document:
    document = Document(**{"file_name": "faktura.pdf", "sha256": SHA, **values})
    session.add(document)
    await session.flush()
    return document


def invoice(document_id: int) -> Invoice:
    return Invoice(
        document_id=document_id,
        number="FV/1/2026",
        seller_name="Bitwise Sp. z o.o.",
        issue_date=date(2026, 1, 31),
        net=Decimal("1000.10"),
        vat=Decimal("230.02"),
        gross=Decimal("1230.12"),
    )


async def test_document_defaults(session: AsyncSession) -> None:
    document = await add_document(session)
    await session.refresh(document)

    assert document.status == DocumentStatus.PENDING
    assert document.doc_type is None
    assert document.is_scan is False
    assert document.page_texts is None
    assert document.created_at.utcoffset() is not None
    assert await session.scalar(select(Document.id).where(Document.page_texts.is_(None)))


async def test_page_texts_round_trip(session: AsyncSession) -> None:
    document = await add_document(session, pages=2, page_texts=["strona 1: zażółć", ""])
    await session.refresh(document)

    assert document.page_texts == ["strona 1: zażółć", ""]


async def test_sha256_is_unique(session: AsyncSession) -> None:
    await add_document(session)

    with pytest.raises(IntegrityError, match="uq_documents_sha256"):
        await add_document(session, file_name="kopia.pdf")


@pytest.mark.parametrize(
    ("column", "constraint"),
    [("status", "ck_documents_status"), ("doc_type", "ck_documents_doc_type")],
)
async def test_unknown_status_or_type_is_rejected(
    session: AsyncSession, column: str, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        await add_document(session, **{column: "banana"})


@pytest.mark.parametrize("doc_type", list(DocType))
async def test_every_domain_type_is_accepted(session: AsyncSession, doc_type: DocType) -> None:
    for number, status in enumerate(DocumentStatus):
        await add_document(session, sha256=f"{number:064}", doc_type=doc_type, status=status)


async def test_money_comes_back_as_decimal(session: AsyncSession) -> None:
    document = await add_document(session)
    session.add(invoice(document.id))
    session.add(Contract(document_id=document.id, counterparty="ACME", value=Decimal("48000.00")))
    session.add(
        LlmCall(
            purpose="extract",
            model="claude-sonnet-5-5",
            tokens_in=10,
            tokens_out=2,
            cost_usd=Decimal("0.000123"),
            latency_ms=900,
            ok=True,
        )
    )
    await session.flush()
    session.expire_all()

    stored = (await session.scalars(select(Invoice))).one()
    assert (stored.net, stored.vat, stored.gross) == (
        Decimal("1000.10"),
        Decimal("230.02"),
        Decimal("1230.12"),
    )
    assert (stored.currency, stored.paid) == ("PLN", False)
    assert (await session.scalars(select(Contract.value))).one() == Decimal("48000.00")
    assert (await session.scalars(select(LlmCall.cost_usd))).one() == Decimal("0.000123")


async def test_postgres_generates_tsv_from_chunk_text(session: AsyncSession) -> None:
    document = await add_document(session)
    session.add(
        Chunk(
            document_id=document.id,
            page=4,
            text="Kara umowna za opóźnienie",
            embedding=[0.0] * EMBEDDING_DIM,
        )
    )
    await session.flush()

    query = func.websearch_to_tsquery("simple", "kara opóźnienie")
    found = await session.scalars(select(Chunk.page).where(Chunk.tsv.bool_op("@@")(query)))

    assert found.all() == [4]


async def test_deleting_document_removes_its_data_but_keeps_llm_costs(
    session: AsyncSession,
) -> None:
    document = await add_document(session)
    session.add(invoice(document.id))
    session.add(Contract(document_id=document.id, counterparty="ACME"))
    session.add(Chunk(document_id=document.id, page=1, text="x", embedding=[0.0] * EMBEDDING_DIM))
    session.add(
        LlmCall(
            document_id=document.id,
            purpose="classify",
            model="claude-haiku-5-5",
            tokens_in=1,
            tokens_out=1,
            cost_usd=Decimal("0"),
            latency_ms=1,
            ok=True,
        )
    )
    await session.flush()

    await session.execute(delete(Document).where(Document.id == document.id))
    session.expire_all()

    for model in (Invoice, Contract, Chunk):
        assert await session.scalar(select(func.count()).select_from(model)) == 0
    assert (await session.scalars(select(LlmCall.document_id))).all() == [None]
