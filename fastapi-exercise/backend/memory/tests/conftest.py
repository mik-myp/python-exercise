from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app import create_app
from app.config import Settings
from app.store import MemoryStore

TEST_SECRET_KEY = "test-secret-key-at-least-32-bytes-long!"


@pytest.fixture
def settings() -> Settings:
    return Settings(secret_key=TEST_SECRET_KEY)


@pytest.fixture
def store() -> MemoryStore:
    return MemoryStore()


@pytest.fixture
def client(settings: Settings, store: MemoryStore) -> TestClient:
    app = create_app(settings=settings, store=store)
    return TestClient(app)


@pytest.fixture
def auth_headers_factory(client: TestClient) -> Callable[[str, str], dict[str, str]]:
    """注册并登录指定账号，返回 Bearer 请求头。"""

    def _make_headers(username: str, password: str = "secret1234") -> dict[str, str]:
        reg = client.post(
            "/api/v1/auth/register",
            json={"username": username, "password": password},
        )
        assert reg.status_code == 201
        login = client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make_headers
