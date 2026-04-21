from packages.domain.src.models import Base
from apps.api.app.db.session import engine

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
