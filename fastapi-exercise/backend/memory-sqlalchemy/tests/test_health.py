from app.main import app
from fastapi.testclient import TestClient


def test_health():
    """检查健康接口的状态码和响应内容"""
    with TestClient(app) as client:
        response = client.get("/api/v2/health")

        assert response.status_code == 200

        assert response.json() == {"status": "ok", "version": "v2"}
