from __future__ import annotations
import json
import re
from dataclasses import dataclass
from pathlib import Path
import openpyxl
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.common.src.provenance import stable_sha256
from packages.domain.src.models import Source, SourceCardVersion, SourceSchedule

REQUIRED_COLUMNS = [
    "Source #", "Source Name", "Website URL", "Category", "Country / Region", "Language",
    "Existing Tier", "Source Priority", "Jurisdiction", "Connector Type", "Parser Method",
    "Schedule / SLA", "Anti-bot Risk", "Legal / Compliance Note", "Expected Signal Type",
    "Opportunity Yield Estimate", "Count Estimate", "Count Estimate Basis",
    "Ability to Advanced Filtering", "Top Keywords Selection", "Company Information Collection",
    "Proceedings Document Collection", "Implementation Notes",
]

TIER_MAP = {1: 1, 2: 2, 3: 3, "1": 1, "2": 2, "3": 3}
CONNECTOR_MAP = {
    "api": "api",
    "feed": "bulk",
    "xml": "bulk",
    "listing portal": "http_scrape",
    "search/listing portal": "http_scrape",
    "http": "http_scrape",
    "browser": "headless",
    "headless": "headless",
}
PARSER_MAP = {"html": "html", "pdf": "pdf", "ocr": "ocr", "xml": "xml", "json": "json"}

@dataclass
class ImportStats:
    inserted: int = 0
    updated: int = 0
    cards_written: int = 0

def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return re.sub(r"-{2,}", "-", value)

def normalize_connector(value: str | None) -> str:
    if not value:
        return "unknown"
    lower = value.lower()
    for key, normalized in CONNECTOR_MAP.items():
        if key in lower:
            return normalized
    return "unknown"

def normalize_parser(value: str | None) -> str:
    if not value:
        return "unknown"
    lower = value.lower()
    hits = [normalized for key, normalized in PARSER_MAP.items() if key in lower]
    return hits[0] if len(hits) == 1 else ("mixed" if len(hits) > 1 else "unknown")

def parse_schedule(value: str | None) -> tuple[int | None, int | None]:
    if not value:
        return None, None
    lower = value.lower()
    hours_match = re.search(r"every\s+(\d+)h", lower)
    interval = int(hours_match.group(1)) * 60 if hours_match else None
    sla_match = re.search(r"sla\s+(\d+)h", lower)
    return interval, int(sla_match.group(1)) if sla_match else None

def infer_legal_status(note: str | None) -> str:
    if not note:
        return "required"
    lower = note.lower()
    if "block" in lower or "forbid" in lower:
        return "blocked"
    if "review" in lower:
        return "pending"
    return "required"

def source_card_payload(row: dict) -> dict:
    interval_minutes, sla_hours = parse_schedule(row.get("Schedule / SLA"))
    source_id = f"{slugify(str(row['Country / Region']))}-{slugify(str(row['Source Name']))}"
    keywords = [kw.strip() for kw in str(row.get("Top Keywords Selection") or "").split(";") if kw.strip()]
    return {
        "source_id": source_id,
        "name": row["Source Name"],
        "country": row["Country / Region"],
        "language": str(row["Language"]).lower(),
        "tier": TIER_MAP.get(row["Existing Tier"], 3),
        "category": row["Category"],
        "connector": normalize_connector(row["Connector Type"]),
        "base_url": row["Website URL"],
        "fetch_mode": row["Connector Type"],
        "schedule": {"interval_minutes": interval_minutes, "sla_hours": sla_hours, "raw": row.get("Schedule / SLA"), "timezone": "Europe/Brussels"},
        "politeness": {"anti_bot_risk": row.get("Anti-bot Risk"), "respect_robots": True, "min_delay_s": 3, "max_delay_s": 8, "concurrency": 1},
        "parser": {"route": normalize_parser(row.get("Parser Method")), "hint": row.get("Parser Method")},
        "legal_review_status": infer_legal_status(row.get("Legal / Compliance Note")),
        "owner": "team-ingest-core",
        "on_failure": {"action": "alert_and_isolate"},
        "keyword_pack": {"original": keywords, "raw": row.get("Top Keywords Selection")},
        "document_collection_profile": row.get("Proceedings Document Collection"),
        "company_info_profile": row.get("Company Information Collection"),
        "release_wave": "release_1",
    }

def import_workbook(db: Session, workbook_path: str, source_card_root: str) -> ImportStats:
    wb = openpyxl.load_workbook(workbook_path)
    ws = wb["Implementation Blueprint"]
    headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ValueError(f"Workbook missing required columns: {missing}")
    header_index = {name: idx + 1 for idx, name in enumerate(headers)}
    stats = ImportStats()
    Path(source_card_root).mkdir(parents=True, exist_ok=True)

    for row_num in range(2, ws.max_row + 1):
        row = {name: ws.cell(row_num, header_index[name]).value for name in headers}
        if not row.get("Source Name") or not row.get("Website URL"):
            continue

        card = source_card_payload(row)
        source_id = card["source_id"]
        existing = db.scalar(select(Source).where(Source.source_id == source_id))
        if existing:
            source = existing
            stats.updated += 1
        else:
            source = Source(source_id=source_id, name=str(row["Source Name"]), website_url=str(row["Website URL"]),
                            category=str(row["Category"]), country=str(row["Country / Region"]), language=str(row["Language"]).lower(),
                            tier=TIER_MAP.get(row["Existing Tier"], 3), source_priority=str(row["Source Priority"] or "") or None,
                            jurisdiction=str(row["Jurisdiction"] or "") or None, connector_type=normalize_connector(row["Connector Type"]),
                            parser_method=normalize_parser(row["Parser Method"]), schedule_sla=str(row["Schedule / SLA"] or "") or None,
                            anti_bot_risk=str(row["Anti-bot Risk"] or "") or None, legal_compliance_note=str(row["Legal / Compliance Note"] or "") or None,
                            expected_signal_type=str(row["Expected Signal Type"] or "") or None,
                            opportunity_yield_estimate=str(row["Opportunity Yield Estimate"] or "") or None, count_estimate=str(row["Count Estimate"] or "") or None,
                            count_estimate_basis=str(row["Count Estimate Basis"] or "") or None,
                            advanced_filtering_capability=str(row["Ability to Advanced Filtering"] or "") or None,
                            keywords=str(row["Top Keywords Selection"] or "") or None,
                            company_information_collection=str(row["Company Information Collection"] or "") or None,
                            proceedings_document_collection=str(row["Proceedings Document Collection"] or "") or None,
                            implementation_notes=str(row["Implementation Notes"] or "") or None,
                            legal_review_status=card["legal_review_status"], release_wave="release_1")
            db.add(source)
            db.flush()
            stats.inserted += 1

        source.name = str(row["Source Name"])
        source.website_url = str(row["Website URL"])
        source.category = str(row["Category"])
        source.country = str(row["Country / Region"])
        source.language = str(row["Language"]).lower()
        source.tier = TIER_MAP.get(row["Existing Tier"], 3)
        source.source_priority = str(row["Source Priority"] or "") or None
        source.jurisdiction = str(row["Jurisdiction"] or "") or None
        source.connector_type = normalize_connector(row["Connector Type"])
        source.parser_method = normalize_parser(row["Parser Method"])
        source.schedule_sla = str(row["Schedule / SLA"] or "") or None
        source.anti_bot_risk = str(row["Anti-bot Risk"] or "") or None
        source.legal_compliance_note = str(row["Legal / Compliance Note"] or "") or None
        source.expected_signal_type = str(row["Expected Signal Type"] or "") or None
        source.opportunity_yield_estimate = str(row["Opportunity Yield Estimate"] or "") or None
        source.count_estimate = str(row["Count Estimate"] or "") or None
        source.count_estimate_basis = str(row["Count Estimate Basis"] or "") or None
        source.advanced_filtering_capability = str(row["Ability to Advanced Filtering"] or "") or None
        source.keywords = str(row["Top Keywords Selection"] or "") or None
        source.company_information_collection = str(row["Company Information Collection"] or "") or None
        source.proceedings_document_collection = str(row["Proceedings Document Collection"] or "") or None
        source.implementation_notes = str(row["Implementation Notes"] or "") or None
        source.legal_review_status = card["legal_review_status"]

        interval_minutes, sla_hours = parse_schedule(source.schedule_sla)
        schedule = source.schedules[0] if source.schedules else SourceSchedule(source=source)
        db.add(schedule)
        schedule.interval_minutes = interval_minutes
        schedule.sla_hours = sla_hours
        schedule.timezone = "Europe/Brussels"
        schedule.business_hours_only = 1 if source.tier == 1 else 0

        card_json = json.dumps(card, sort_keys=True)
        checksum = stable_sha256(card_json)
        latest_version = max((v.version for v in source.card_versions), default=0)
        latest_checksum = next((v.checksum_sha256 for v in sorted(source.card_versions, key=lambda x: x.version, reverse=True)), None)
        if checksum != latest_checksum:
            for version in source.card_versions:
                version.active = 0
            db.add(SourceCardVersion(source=source, version=latest_version + 1, card_json=card, checksum_sha256=checksum, active=1))

        (Path(source_card_root) / f"{source_id}.yaml").write_text(yaml.safe_dump(card, sort_keys=False, allow_unicode=True), encoding="utf-8")
        stats.cards_written += 1

    db.commit()
    return stats
