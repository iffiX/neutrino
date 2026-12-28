"""The Origin belt: a foreign Origin on a write or a websocket is refused before its route."""

import pytest
from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from neutrino_hub.web.origin_guard import OriginGuardMiddleware


@pytest.fixture()
def client():
    app = FastAPI()
    app.add_middleware(OriginGuardMiddleware)

    @app.post("/api/thing")
    def write():
        return {"written": True}

    @app.get("/api/thing")
    def read():
        return {"read": True}

    @app.websocket("/ws/thing")
    async def socket(websocket: WebSocket):
        await websocket.accept()
        await websocket.send_json({"opened": True})
        await websocket.close()

    return TestClient(app)


def test_a_write_without_an_origin_passes(client):
    assert client.post("/api/thing").json() == {"written": True}


def test_a_same_origin_write_passes(client):
    response = client.post("/api/thing", headers={"origin": "http://testserver"})
    assert response.status_code == 200


def test_a_foreign_origin_write_is_refused_with_the_code(client):
    response = client.post("/api/thing", headers={"origin": "http://evil.example"})
    assert response.status_code == 403
    assert response.json() == {"detail": {"code": "origin_refused", "params": {}}}


def test_a_null_origin_write_is_refused(client):
    assert client.post("/api/thing", headers={"origin": "null"}).status_code == 403


def test_the_same_host_on_another_port_is_foreign(client):
    response = client.post("/api/thing", headers={"origin": "http://testserver:8081"})
    assert response.status_code == 403


def test_the_default_port_spelled_out_still_matches(client):
    response = client.post("/api/thing", headers={"origin": "http://testserver:80"})
    assert response.status_code == 200


def test_a_read_with_a_foreign_origin_is_left_alone(client):
    response = client.get("/api/thing", headers={"origin": "http://evil.example"})
    assert response.json() == {"read": True}


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_every_write_method_is_guarded(client, method):
    response = getattr(client, method)(
        "/api/thing", headers={"origin": "http://evil.example"}
    )
    assert response.status_code == 403


def test_a_websocket_without_an_origin_opens(client):
    with client.websocket_connect("/ws/thing") as socket:
        assert socket.receive_json() == {"opened": True}


def test_a_same_origin_websocket_opens(client):
    with client.websocket_connect(
        "/ws/thing", headers={"origin": "http://testserver"}
    ) as socket:
        assert socket.receive_json() == {"opened": True}


def test_a_websocket_through_a_loopback_forward_opens(client):
    headers = {"origin": "http://127.0.0.1:41234", "host": "127.0.0.1:41234"}
    with client.websocket_connect("/ws/thing", headers=headers) as socket:
        assert socket.receive_json() == {"opened": True}


@pytest.mark.parametrize(
    "origin", ["http://evil.example", "http://testserver:19000", "null"]
)
def test_a_foreign_origin_websocket_is_closed_before_it_opens(client, origin):
    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect("/ws/thing", headers={"origin": origin}):
            pass
    assert refused.value.code == 1008
