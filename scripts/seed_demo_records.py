from apps.api.app.db.session import SessionLocal
from apps.api.app.db.init_db import init_db
from packages.domain.src.models import ExtractedRecord

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        if not db.query(ExtractedRecord).count():
            db.add(ExtractedRecord(record_uid="sha256:demo", source_id="it-portale-vendite-pubbliche", source_url="https://pvp.giustizia.it/demo", parser_version="html.v1", extraction_status="parsed", extraction_confidence=0.91, payload_json={"debtor_name": "Demo SRL", "event_type": "liquidation_notice"}))
            db.commit()
    finally:
        db.close()
