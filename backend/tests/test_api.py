from fastapi.testclient import TestClient
from app.main import app


def test_health_and_areas():
    with TestClient(app) as client:
        assert client.get('/health').json() == {'status': 'healthy'}
        response = client.get('/api/areas')
        assert response.status_code == 200
        assert any(a['area_name'] == 'Greater Cairo' for a in response.json())
        assert client.get('/api/stops?limit=1').status_code == 200
        assert client.get('/api/stops?limit=0').status_code == 422
