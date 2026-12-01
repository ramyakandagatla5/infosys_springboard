import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
import pytest

# Configure test environment BEFORE any app imports
os.environ["DATABASE_URL"] = "sqlite:///./test_career.db"
os.environ["TESTING"] = "true"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-only-min-32-chars"
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db, engine, SessionLocal
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Create all tables in SQLite test database."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_career.db"):
        try:
            os.remove("./test_career.db")
        except OSError:
            pass


@pytest.fixture
def db_session():
    """Provides a fresh database session for a test."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    """FastAPI TestClient with overridden get_db dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def registered_user(client):
    """Fixture that registers a user and returns email & password."""
    user_data = {
        "full_name": "Vijay Sharma",
        "email": "vijay.sharma@example.com",
        "password": "Password123!"
    }
    client.post("/api/auth/register", json=user_data)
    return user_data


@pytest.fixture
def auth_headers(client, registered_user):
    """Fixture that logs in the registered user and returns bearer authorization headers."""
    login_res = client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]}
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
