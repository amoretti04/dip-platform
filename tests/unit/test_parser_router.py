import fitz
from packages.parsers.src.router import parse_payload

def test_parse_html_extracts_title():
    html = b"<html><head><title>Example</title></head><body><h1>Hello insolvency administrator</h1></body></html>"
    parsed = parse_payload(html, "text/html", {"route": "html", "keyword_pack": ["insolvency"]}, card_language="en", source_url="https://example.test")
    assert parsed.kind == "html"
    assert parsed.title == "Example"
    assert parsed.fields["signals"]
    assert parsed.field_provenance["title"]["selector"] == "title"

def test_parse_pdf_extracts_text():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Bankruptcy administrator appointment for Example GmbH")
    pdf = doc.tobytes()
    parsed = parse_payload(pdf, "application/pdf", {"route": "pdf", "keyword_pack": ["bankruptcy"]}, card_language="en", source_url="https://example.test/doc.pdf")
    assert parsed.kind == "pdf"
    assert parsed.fields["page_count"] == 1
    assert parsed.confidence >= 0.4
