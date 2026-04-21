from apps.api.app.db.init_db import init_db
from apps.api.app.db.session import SessionLocal
from apps.api.app.services.source_importer import import_workbook
from packages.common.src.config import get_settings

if __name__ == "__main__":
    init_db()
    session = SessionLocal()
    try:
        stats = import_workbook(session, "/mnt/data/Distressed_Investment_Sources_Implementation_Blueprint.xlsx", get_settings().source_card_root)
        print(stats)
    finally:
        session.close()
