"""Integration tests for FastAPI endpoints using an isolated temporary test database."""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import get_db
from app.main import app
from app.models import Base
from app.regulatory.seed import seed_regulatory_knowledge_base


@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db_path = tmp_path / "test_bill_wakeel.db"
    test_storage_path = tmp_path / "storage"
    test_storage_path.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(test_storage_path))
    monkeypatch.setenv("ENABLE_REGULATORY_SCHEDULER", "false")
    from app.core.config import get_settings

    get_settings.cache_clear()

    engine = create_engine(
        f"sqlite:///{test_db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        seed_regulatory_knowledge_base(db)
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def test_health_and_system_status(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    status = client.get("/api/v1/system/status")
    assert status.status_code == 200
    data = status.json()
    assert data["agent_mode"] in {"demo_fallback", "gemini_tools"}


def test_demo_bill_pdf_upload_investigation_and_report(client: TestClient):
    pdf_resp = client.get("/api/v1/demo/bills/demo_slab_overcharge/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"

    up_resp = client.post(
        "/api/v1/bills/upload",
        files={"file": ("demo_slab_overcharge.pdf", pdf_resp.content, "application/pdf")},
    )
    assert up_resp.status_code == 200
    up_data = up_resp.json()
    assert up_data["extraction_method"] == "pymupdf_text"
    assert up_data["extracted_fields"]["units_consumed"] == 260

    inv_resp = client.post(
        "/api/v1/investigations",
        json={
            "bill_upload_id": up_data["bill_upload_id"],
            "complaint_text": "My September IESCO bill seems too high for 260 units.",
            "input_channel": "text",
        },
    )
    assert inv_resp.status_code == 200
    inv = inv_resp.json()
    assert inv["result_category"] == "confirmed_calculation_discrepancy"
    assert inv["difference_pkr"] > 0
    assert inv["complaint_draft"] is not None

    patch_resp = client.patch(
        f"/api/v1/investigations/{inv['id']}/complaint",
        json={"consumer_approved": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["consumer_approved"] is True

    rep_resp = client.get(f"/api/v1/investigations/{inv['id']}/report.pdf")
    assert rep_resp.status_code == 200
    assert rep_resp.content[:4] == b"%PDF"


def test_upload_validation_rejects_invalid_extension(client: TestClient):
    bad = client.post(
        "/api/v1/bills/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad.status_code == 400


def test_regulatory_review_and_conflict_guard(client: TestClient):
    rules = client.get("/api/v1/regulatory/rules").json()
    assert len(rules) >= 5

    conflicted = next(r for r in rules if r["verification_status"] == "conflicted")
    res_no_notes = client.post(
        f"/api/v1/admin/rules/{conflicted['id']}/review",
        json={"decision": "approve", "reviewer_name": "Test Admin"},
    )
    assert res_no_notes.status_code == 409

    pending = next(r for r in rules if r["verification_status"] == "pending_review")
    res_reject = client.post(
        f"/api/v1/admin/rules/{pending['id']}/review",
        json={"decision": "reject", "reviewer_name": "Test Admin", "notes": "Superseded draft"},
    )
    assert res_reject.status_code == 200
    assert res_reject.json()["verification_status"] == "rejected"
