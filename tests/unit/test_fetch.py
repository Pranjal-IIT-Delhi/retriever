import httpx
import pytest
import respx

from retriever.context import RunContext
from retriever.fetch import fetch_document, pdf_to_text


def make_pdf(pages: list[str]) -> bytes:
    """Build a minimal valid PDF with one line of Helvetica text per page."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>")
    font_id = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        content_id = 4 + 2 * i
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_id} 0 R "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>"
        )
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = b"%PDF-1.4\n"
    offsets = []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


ARTICLE = "<html><head><title>Bridges</title></head><body><nav>Menu</nav><article><h1>Bridges</h1>" + "".join(
    f"<p>Paragraph {i}: suspension bridges carry loads through cables anchored at each end of the span.</p>" for i in range(8)
) + "</article><footer>Copyright</footer></body></html>"


def test_pdf_text_keeps_page_offsets():
    text, offsets = pdf_to_text(make_pdf(["first page words", "second page words"]), max_pages=10)
    assert "first page words" in text and "second page words" in text
    assert offsets[0] == 0
    assert text[offsets[1] :].startswith("second page")


@pytest.mark.asyncio
@respx.mock
async def test_html_and_pdf_and_failures(settings):
    settings.min_document_chars = 10
    respx.get("https://site.org/article").mock(
        return_value=httpx.Response(200, html=ARTICLE, headers={"content-type": "text/html; charset=utf-8"})
    )
    respx.get("https://site.org/report.pdf").mock(
        return_value=httpx.Response(200, content=make_pdf(["alpha beta gamma", "delta epsilon"]), headers={"content-type": "application/pdf"})
    )
    respx.get("https://site.org/missing").mock(return_value=httpx.Response(404))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        html_doc = await fetch_document(ctx, "https://site.org/article", "hint")
        pdf_doc = await fetch_document(ctx, "https://site.org/report.pdf", "Report")
        missing = await fetch_document(ctx, "https://site.org/missing")
        skipped = await fetch_document(ctx, "https://www.youtube.com/watch?v=1")
    assert html_doc.kind == "html" and "suspension bridges" in html_doc.text
    assert "Menu" not in html_doc.text and html_doc.title == "Bridges"
    assert pdf_doc.kind == "pdf" and len(pdf_doc.page_offsets) == 2 and pdf_doc.title == "Report"
    assert missing is None and skipped is None
    assert ctx.stats.pages_fetched == 2 and ctx.stats.pages_failed == 1


@pytest.mark.asyncio
@respx.mock
async def test_reader_fallback_used_when_local_fetch_fails(settings):
    settings.reader_fallback = "jina"
    settings.min_document_chars = 10
    respx.get("https://blocked.org/page").mock(return_value=httpx.Response(403))
    respx.get("https://r.jina.ai/https://blocked.org/page").mock(
        return_value=httpx.Response(200, text="Readable text recovered through the reader service.")
    )
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        doc = await fetch_document(ctx, "https://blocked.org/page")
    assert doc is not None and "Readable text" in doc.text
