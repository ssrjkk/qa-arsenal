"""Hermetic unit tests for HTTPClient (mocked transport, no real network)."""

from types import SimpleNamespace

import pytest

from core.http_client import HTTPClient


@pytest.fixture
def client():
    c = HTTPClient(base_url="https://stub.hh.ru", timeout=5, max_retries=1, skip_throttle=True)
    yield c
    c.close()


class TestBuildUrl:
    def test_relative_path(self, client):
        assert client._build_url("/vacancies") == "https://stub.hh.ru/vacancies"

    def test_absolute_url_kept(self, client):
        assert client._build_url("https://other.example/x") == "https://other.example/x"


class TestRequest:
    def test_get_success(self, client, monkeypatch):
        response = SimpleNamespace(status_code=200, text="{}", url="u")

        def fake_request(method, url, params=None, json=None, headers=None, timeout=None):
            return response

        monkeypatch.setattr(client.session, "request", fake_request)
        r = client.get("/vacancies", params={"text": "qa"})
        assert r.status_code == 200

    def test_timeout_raises(self, client, monkeypatch):
        import requests

        def fake_request(method, url, params=None, json=None, headers=None, timeout=None):
            raise requests.exceptions.Timeout()

        monkeypatch.setattr(client.session, "request", fake_request)
        with pytest.raises(requests.exceptions.Timeout):
            client.get("/vacancies")

    def test_post_passes_json(self, client, monkeypatch):
        captured = {}

        def fake_request(method, url, params=None, json=None, headers=None, timeout=None):
            captured.update(method=method, url=url, json=json)
            return SimpleNamespace(status_code=200, text="{}", url="u")

        monkeypatch.setattr(client.session, "request", fake_request)
        client.post("/resumes", json={"title": "t"})
        assert captured["method"] == "POST"
        assert captured["url"] == "https://stub.hh.ru/resumes"
        assert captured["json"] == {"title": "t"}

    def test_headers_forwarded(self, client, monkeypatch):
        captured = {}

        def fake_request(method, url, params=None, json=None, headers=None, timeout=None):
            captured["headers"] = headers
            return SimpleNamespace(status_code=200, text="{}", url="u")

        monkeypatch.setattr(client.session, "request", fake_request)
        client.get("/x", headers={"X-Test": "1"})
        assert captured["headers"] == {"X-Test": "1"}


class TestRetryBudget:
    @pytest.mark.parametrize("budget", [0, 1, 2, 3])
    def test_configured_retry_budget(self, budget):
        with HTTPClient(base_url="https://fixture.invalid", max_retries=budget) as client:
            for scheme in ("http://", "https://"):
                retries = client.session.get_adapter(scheme).max_retries
                assert retries.total == budget
                assert "POST" not in retries.allowed_methods
                assert "PATCH" not in retries.allowed_methods

    def test_negative_retry_budget_rejected(self):
        with pytest.raises(ValueError, match="max_retries"):
            HTTPClient(base_url="https://fixture.invalid", max_retries=-1)


class TestPrivateDiagnostics:
    def test_request_response_and_error_logs_omit_private_data(self, monkeypatch, caplog):
        import logging

        import requests

        with caplog.at_level(logging.DEBUG, logger="api_tests"):
            with HTTPClient(
                base_url="https://user:fixture-password@fixture.invalid", skip_throttle=True
            ) as client:
                monkeypatch.setattr(
                    client.session, "request", lambda **kw: SimpleNamespace(status_code=200)
                )
                client.post(
                    "/fake/fixture-ident?query=fixture-query", json={"value": "fixture-payload"}
                )

                def fail(**kw):
                    raise requests.exceptions.Timeout("fixture-private-error")

                monkeypatch.setattr(client.session, "request", fail)
                with pytest.raises(requests.exceptions.Timeout):
                    client.get("/fake/fixture-ident", params={"name": "fixture-params"})
        for sensitive in (
            "fixture-password",
            "fixture-ident",
            "fixture-query",
            "fixture-payload",
            "fixture-params",
            "fixture-private-error",
        ):
            assert sensitive not in caplog.text
        assert "POST -> 200" in caplog.text
        assert "Timeout on GET" in caplog.text
