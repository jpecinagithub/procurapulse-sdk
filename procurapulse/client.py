"""ProcuraPulse API client (standard library only, no dependencies)."""

from __future__ import annotations

import hashlib
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

RAPIDAPI_HOST = "procurapulse-spain-eu-public-tenders-api.p.rapidapi.com"
DEFAULT_BASE_URL = f"https://{RAPIDAPI_HOST}"


class ProcuraPulseError(Exception):
    """Raised when the API returns an error response."""

    def __init__(self, status: int, message: str, payload: Any = None):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message
        self.payload = payload


class ProcuraPulse:
    """Client for the ProcuraPulse API.

    Two ways to authenticate:

    * Via RapidAPI (normal): pass ``api_key`` with your RapidAPI key.
      Requests go to the RapidAPI host with ``X-RapidAPI-Key`` and
      ``X-RapidAPI-Host`` headers, and your plan quota applies
      (BASIC 100/month, PRO 10,000, ULTRA 50,000, MEGA 150,000).
    * Direct (only if the operator gave you a direct key): pass
      ``direct_key`` and ``base_url``. Requests use ``X-API-Key``.

    After each call, ``client.quota`` holds the quota headers returned
    by the API (limit, remaining, reset) when present.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        direct_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ):
        if not api_key and not direct_key:
            raise ValueError("Provide api_key (RapidAPI) or direct_key")
        self.api_key = api_key
        self.direct_key = direct_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.quota: dict[str, Optional[str]] = {}

    # -- low level -----------------------------------------------------
    def _request(self, method: str, path: str, params: Optional[dict] = None,
                 body: Optional[dict] = None) -> Any:
        clean = {k: v for k, v in (params or {}).items() if v is not None}
        url = self.base_url + path
        if clean:
            url += "?" + urllib.parse.urlencode(clean)
        headers = {"Accept": "application/json"}
        if self.direct_key:
            headers["X-API-Key"] = self.direct_key
        else:
            headers["X-RapidAPI-Key"] = self.api_key or ""
            headers["X-RapidAPI-Host"] = urllib.parse.urlparse(self.base_url).netloc
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                self._save_quota(response.headers)
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            self._save_quota(exc.headers)
            raw = exc.read().decode("utf-8", "replace")
            try:
                payload = json.loads(raw)
                message = payload.get("error") or payload.get("message") or raw
            except json.JSONDecodeError:
                payload, message = raw, raw
            raise ProcuraPulseError(exc.code, str(message), payload) from exc

    def _save_quota(self, headers) -> None:
        if headers is None:
            return
        self.quota = {
            "limit": headers.get("X-Quota-Limit"),
            "remaining": headers.get("X-Quota-Remaining"),
            "reset": headers.get("X-Quota-Reset"),
        }

    # -- tenders -------------------------------------------------------
    def tenders(self, **filters) -> dict:
        """List tenders. Filters: country, region (NUTS prefix), cpv
        (code or prefix), keyword, buyer, min_value, max_value,
        publication_from/to, deadline_from/to, contract_type,
        procedure_type, source (TED|PLACSP), status
        (open|closed|awarded|published), tag, page, limit (max 100), sort."""
        return self._request("GET", "/v1/tenders", filters)

    def tender(self, tender_id: str) -> dict:
        """One tender by internal id or official source id."""
        return self._request("GET", f"/v1/tenders/{urllib.parse.quote(str(tender_id), safe='')}")

    def search(self, q: str, **filters) -> dict:
        """Full-text search in Spanish with relevance ranking.
        Supports "exact phrase" and -exclusion syntax, plus tenders filters."""
        return self._request("GET", "/v1/search", {"q": q, **filters})

    def deadlines(self, days: int = 30, **filters) -> dict:
        """Open tenders closing within the next ``days`` days."""
        return self._request("GET", "/v1/deadlines", {"days": days, **filters})

    def buyers(self, **filters) -> dict:
        """Contracting authorities ranked by volume. Filters: q, source,
        country, page, limit, sort."""
        return self._request("GET", "/v1/buyers", filters)

    def catalogue_cpv(self, **filters) -> dict:
        """CPV catalogue with tender counts. Filters: level, prefix."""
        return self._request("GET", "/v1/catalogues/cpv", filters)

    def catalogue_nuts(self, **filters) -> dict:
        """NUTS catalogue with tender counts. Filters: level, prefix."""
        return self._request("GET", "/v1/catalogues/nuts", filters)

    def stats(self) -> dict:
        """Aggregate statistics by source, status, sector, region and more."""
        return self._request("GET", "/v1/stats")

    def sources(self) -> dict:
        """Sources, honest coverage and last sync of each feed."""
        return self._request("GET", "/v1/sources")

    # -- alerts (paid plans) -------------------------------------------
    def create_alert(self, name: str, webhook_url: str, **filters) -> dict:
        """Create a saved-search alert. The response includes the signing
        secret (shown once). BASIC cannot create alerts; PRO 3, ULTRA 10,
        MEGA 30."""
        return self._request("POST", "/v1/alerts",
                             body={"name": name, "webhook_url": webhook_url, **filters})

    def alerts(self) -> dict:
        return self._request("GET", "/v1/alerts")

    def alert(self, alert_id: str) -> dict:
        return self._request("GET", f"/v1/alerts/{alert_id}")

    def update_alert(self, alert_id: str, **changes) -> dict:
        return self._request("PATCH", f"/v1/alerts/{alert_id}", body=changes)

    def delete_alert(self, alert_id: str) -> dict:
        return self._request("DELETE", f"/v1/alerts/{alert_id}")

    def test_alert(self, alert_id: str) -> dict:
        """Send a signed test event to the alert webhook."""
        return self._request("POST", f"/v1/alerts/{alert_id}/test")

    def alert_deliveries(self, alert_id: str) -> dict:
        return self._request("GET", f"/v1/alerts/{alert_id}/deliveries")


def verify_webhook_signature(secret: str, body: bytes, signature_header: str) -> bool:
    """Verify an X-ProcuraPulse-Signature header (``sha256=<hex>``)
    against the exact request body bytes and your alert secret."""
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header or "")
