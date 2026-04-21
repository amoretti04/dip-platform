from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, User
from apps.api.app.services.auth import AuthService
from apps.api.app.services.audit import AuditService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_auth_user_creation_role_guard_and_audit_log():
    db = setup_db()
    auth = AuthService()
    audit = AuditService()
    admin = auth.get_or_create_user(db, 'admin@dip.local', 'admin')
    analyst = auth.get_or_create_user(db, 'analyst@dip.local', 'analyst')
    auth.require_role(admin, 'admin')
    try:
        auth.require_role(analyst, 'operator', 'admin')
        assert False, 'expected role check failure'
    except Exception:
        pass
    row = audit.log(db, actor=admin, action='replay_dead_letter', target_type='dead_letter', target_id='dlq-1', metadata_json={'count': 1})
    db.commit()
    assert row.id is not None
    assert db.query(User).count() == 2
