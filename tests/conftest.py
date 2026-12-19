from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.config import settings
from backend.database import Base, get_db
from backend.main import app
from backend.scenarios.presets import seed_presets


@pytest.fixture()
def db_session_factory(tmp_path):
    db_file = tmp_path / "test_payresolve.db"
    receipt_dir = tmp_path / "receipts"
    receipt_dir.mkdir(parents=True, exist_ok=True)
    settings.receipt_storage_dir = str(receipt_dir)

    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    import backend.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    # Seed presets once per test DB
    db = TestingSessionLocal()
    try:
        seed_presets(db)
    finally:
        db.close()

    yield TestingSessionLocal
    engine.dispose()


@pytest.fixture()
def client(db_session_factory):
    def _override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def demo_headers():
    return {"X-Demo-Token": settings.demo_token}
