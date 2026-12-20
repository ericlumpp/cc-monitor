import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

# Tests must never touch the dev DB: refuse to run without a test URL.
TEST_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_URL:
    raise RuntimeError("Set TEST_DATABASE_URL (Neon 'test' branch) before running tests")
if TEST_URL == os.environ.get("DATABASE_URL"):
    raise RuntimeError("TEST_DATABASE_URL must differ from DATABASE_URL")

os.environ["DATABASE_URL"] = TEST_URL
os.environ["CC_MONITOR_API_KEY"] = "test-key"

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clean_events():
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE cc_events, alert_log"))


@pytest.fixture
def client():
    return TestClient(app, headers={"Authorization": "Bearer test-key"})


@pytest.fixture
def anon():
    return TestClient(app)