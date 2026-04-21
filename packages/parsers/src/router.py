from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Any
import fitz
from bs4 import BeautifulSoup

PARSER_VERSION = "release2.parser.v1"

POSITIVE_SIGNAL_PATTERNS = {
    "bankruptcy_filing": ["bankruptcy", "insolvency", "insolvenz", "faillite", "concurso"],
    "restructuring": ["restructuring", "reorganization", "sanierungs", "reorganisation"],
    "administrator_appointment": ["administrator", "trustee", "liquidator", "insolvency practitioner"],
    "asset_sale": ["going concern", "business sale", "asset sale", "auction"],
}
EXCLUSION_PATTERNS = {
    "residential_real_estate": ["residential", "house", "apartment", "flat sale"],
    "consumer_insolvency": ["consumer bankruptcy", "personal bankruptcy", "private individual"],
}

@dataclass(slots=True)
class ParseResult:
    kind: str
    title: str | None
    text_preview: str
    extracted_text: str
    fields: dict[str, Any]
    field_provenance: dict[str, Any]
    confidence: float
    original_language: str | None
    parser_version: str

    def as_payload(self) -> dict[str, Any]:
        return asdict(self)

def _score_confidence(*, title: str | None, text_length: int, matched_signals: int, used_fallback: bool) -> float:
    score = 0.35
    if title:
        score += 0.1
    if text_length > 200:
        score += 0.2
    if text_length > 1500:
        score += 0.1
    score += min(matched_signals * 0.08, 0.24)
    if used_fallback:
        score -= 0.1
    return round(max(0.05, min(score, 0.99)), 2)

def _detect_language(text: str, card_language: str | None) -> str | None:
    lowered = text.lower()
    if any(tok in lowered for tok in ["insolvenz", "gericht", "schuldner"]):
        return "de"
    if any(tok in lowered for tok in ["faillite", "tribunal", "redressement"]):
        return "fr"
    if any(tok in lowered for tok in ["concurso", "juzgado", "insolvencia"]):
        return "es"
    return card_language or "unknown"

def _signal_scan(text: str, keyword_pack: list[str] | None = None) -> tuple[dict[str, list[str]], list[str]]:
    lowered = text.lower()
    positives = {}
    matched_keywords = []
    for signal, patterns in POSITIVE_SIGNAL_PATTERNS.items():
        matches = [pattern for pattern in patterns if pattern in lowered]
        if matches:
            positives[signal] = matches
    for kw in keyword_pack or []:
        if kw.lower() in lowered:
            matched_keywords.append(kw)
    exclusions = [reason for reason, patterns in EXCLUSION_PATTERNS.items() if any(p in lowered for p in patterns)]
    return {
        "positive_signals": positives,
        "exclusions": exclusions,
        "matched_keywords": matched_keywords,
    }, exclusions

def parse_payload(content: bytes, content_type: str, parser_config: dict[str, Any] | None = None, card_language: str | None = None, source_url: str | None = None) -> ParseResult:
    parser_config = parser_config or {}
    parser_route = str(parser_config.get("route") or "unknown")
    keyword_pack = (parser_config.get("keyword_pack") or []) if isinstance(parser_config.get("keyword_pack"), list) else []
    if "html" in parser_route or "text/html" in content_type:
        return parse_html(content, card_language=card_language, source_url=source_url, keyword_pack=keyword_pack)
    if "pdf" in parser_route or "application/pdf" in content_type:
        return parse_pdf(content, card_language=card_language, source_url=source_url, keyword_pack=keyword_pack)
    if "mixed" in parser_route:
        if "pdf" in content_type:
            return parse_pdf(content, card_language=card_language, source_url=source_url, keyword_pack=keyword_pack)
        return parse_html(content, card_language=card_language, source_url=source_url, keyword_pack=keyword_pack)
    return ParseResult(kind="opaque", title=None, text_preview="", extracted_text="", fields={"source_url": source_url}, field_provenance={}, confidence=0.05, original_language=card_language, parser_version=PARSER_VERSION)

def parse_html(content: bytes, *, card_language: str | None, source_url: str | None, keyword_pack: list[str]) -> ParseResult:
    soup = BeautifulSoup(content, "html.parser")
    title = soup.title.text.strip() if soup.title and soup.title.text else None
    text = " ".join(soup.stripped_strings)
    signal_data, exclusions = _signal_scan(text, keyword_pack)
    confidence = _score_confidence(title=title, text_length=len(text), matched_signals=len(signal_data["positive_signals"]), used_fallback=False)
    return ParseResult(
        kind="html",
        title=title,
        text_preview=text[:400],
        extracted_text=text,
        fields={
            "title": title,
            "signals": signal_data["positive_signals"],
            "exclusions": exclusions,
            "matched_keywords": signal_data["matched_keywords"],
            "text_length": len(text),
            "source_url": source_url,
        },
        field_provenance={
            "title": {"selector": "title", "method": "html_parser"},
            "text_preview": {"method": "html_parser", "source_url": source_url},
            "signals": {"method": "keyword_scan", "source_url": source_url},
        },
        confidence=confidence,
        original_language=_detect_language(text, card_language),
        parser_version=PARSER_VERSION,
    )

def parse_pdf(content: bytes, *, card_language: str | None, source_url: str | None, keyword_pack: list[str]) -> ParseResult:
    doc = fitz.open(stream=content, filetype="pdf")
    pages = []
    for page in doc:
        page_text = page.get_text("text") or ""
        if page_text.strip():
            pages.append(page_text)
    text = "\n".join(pages).strip()
    used_fallback = False
    if not text:
        text = ""
        used_fallback = True
    signal_data, exclusions = _signal_scan(text, keyword_pack)
    title = text.splitlines()[0][:180] if text else None
    confidence = _score_confidence(title=title, text_length=len(text), matched_signals=len(signal_data["positive_signals"]), used_fallback=used_fallback)
    return ParseResult(
        kind="pdf",
        title=title,
        text_preview=text[:400],
        extracted_text=text,
        fields={
            "title": title,
            "signals": signal_data["positive_signals"],
            "exclusions": exclusions,
            "matched_keywords": signal_data["matched_keywords"],
            "page_count": len(doc),
            "ocr_attempted": used_fallback,
            "source_url": source_url,
        },
        field_provenance={
            "title": {"method": "pdf_text_extract", "source_url": source_url, "page": 1 if title else None},
            "text_preview": {"method": "pdf_text_extract", "source_url": source_url},
            "signals": {"method": "keyword_scan", "source_url": source_url},
        },
        confidence=confidence,
        original_language=_detect_language(text, card_language),
        parser_version=PARSER_VERSION,
    )
