import logging
import os

import httpx

INTEROP_URL = os.getenv("INTEROP_URL", "http://localhost:8002")
INTEROP_API_KEY = os.getenv("INTEROP_API_KEY", "interop-demo-key")

log = logging.getLogger("tramites.interop")


def fetch_records(document_id: str) -> dict[str, dict] | None:
    """Records by document code, or None if the service is unavailable."""
    try:
        r = httpx.get(
            f"{INTEROP_URL}/citizens/{document_id}/records",
            headers={"X-Api-Key": INTEROP_API_KEY},
            timeout=4,
        )
        r.raise_for_status()
        return {rec["code"]: rec for rec in r.json()["records"]}
    except (httpx.HTTPError, KeyError, ValueError) as e:
        log.warning("Interoperability unavailable: %s", e)
        return None
