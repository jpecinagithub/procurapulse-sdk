"""ProcuraPulse Python SDK.

Official client for the ProcuraPulse API: structured public procurement
data for Spain and the EU (TED notices executed in Spain + Spain's PLACSP
platform), with saved-search alerts and signed webhooks on paid plans.

Subscribe on RapidAPI:
https://rapidapi.com/jpecina/api/procurapulse-spain-eu-public-tenders-api

Example:
    from procurapulse import ProcuraPulse

    client = ProcuraPulse(api_key="YOUR_RAPIDAPI_KEY")
    page = client.tenders(source="PLACSP", status="open", cpv="72", limit=5)
    for tender in page["data"]:
        print(tender["title"], tender["deadline"])

ProcuraPulse is an independent service. Data reused from TED and PLACSP
with source attribution; not an official EU or Spanish government product.
"""

from .client import ProcuraPulse, ProcuraPulseError, verify_webhook_signature

__all__ = ["ProcuraPulse", "ProcuraPulseError", "verify_webhook_signature"]
__version__ = "0.1.0"
