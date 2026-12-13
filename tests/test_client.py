import hashlib
import hmac
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from procurapulse import ProcuraPulse, ProcuraPulseError, verify_webhook_signature  # noqa: E402
import procurapulse.client as client_module  # noqa: E402


class FakeResponse:
    def __init__(self, payload, headers=None):
        self._body = json.dumps(payload).encode()
        self.headers = headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.client = ProcuraPulse(api_key="test-rapidapi-key")

    def test_tenders_builds_url_and_headers(self):
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["url"] = request.full_url
            captured["headers"] = dict(request.header_items())
            return FakeResponse(
                {"success": True, "data": [{"title": "Obra"}]},
                {"X-Quota-Limit": "100", "X-Quota-Remaining": "99"},
            )

        with patch.object(client_module.urllib.request, "urlopen", fake_urlopen):
            page = self.client.tenders(source="PLACSP", status="open", cpv="72", limit=5)

        self.assertEqual(page["data"][0]["title"], "Obra")
        self.assertIn("/v1/tenders?", captured["url"])
        self.assertIn("cpv=72", captured["url"])
        headers = {k.lower(): v for k, v in captured["headers"].items()}
        self.assertEqual(headers["x-rapidapi-key"], "test-rapidapi-key")
        self.assertIn("rapidapi.com", headers["x-rapidapi-host"])
        self.assertEqual(self.client.quota["remaining"], "99")

    def test_none_filters_are_dropped(self):
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["url"] = request.full_url
            return FakeResponse({"success": True, "data": []})

        with patch.object(client_module.urllib.request, "urlopen", fake_urlopen):
            self.client.search("hospital", region=None, status="open")
        self.assertNotIn("region", captured["url"])
        self.assertIn("q=hospital", captured["url"])

    def test_error_raises_with_status(self):
        import io
        import urllib.error

        def fake_urlopen(request, timeout=None):
            raise urllib.error.HTTPError(
                request.full_url, 429, "Too Many Requests", {},
                io.BytesIO(json.dumps({"success": False, "error": "Cuota agotada"}).encode()))

        with patch.object(client_module.urllib.request, "urlopen", fake_urlopen):
            with self.assertRaises(ProcuraPulseError) as ctx:
                self.client.tenders()
        self.assertEqual(ctx.exception.status, 429)
        self.assertIn("Cuota", ctx.exception.message)

    def test_create_alert_posts_body(self):
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["method"] = request.get_method()
            captured["body"] = json.loads(request.data.decode())
            return FakeResponse({"success": True, "data": {"id": "a1"}})

        with patch.object(client_module.urllib.request, "urlopen", fake_urlopen):
            self.client.create_alert("La Rioja TI", "https://example.com/hook",
                                     region="ES23", cpv="72")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["body"]["region"], "ES23")

    def test_direct_key_header(self):
        client = ProcuraPulse(direct_key="direct", base_url="https://example.test/pp")
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["headers"] = {k.lower(): v for k, v in request.header_items()}
            return FakeResponse({"success": True, "data": {}})

        with patch.object(client_module.urllib.request, "urlopen", fake_urlopen):
            client.sources()
        self.assertEqual(captured["headers"]["x-api-key"], "direct")
        self.assertNotIn("x-rapidapi-key", captured["headers"])

    def test_requires_a_key(self):
        with self.assertRaises(ValueError):
            ProcuraPulse()

    def test_webhook_signature(self):
        secret, body = "whsec_test", b'{"event":"tender.new"}'
        good = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_signature(secret, body, good))
        self.assertFalse(verify_webhook_signature(secret, body, "sha256=deadbeef"))
        self.assertFalse(verify_webhook_signature(secret, body + b"x", good))


if __name__ == "__main__":
    unittest.main()
