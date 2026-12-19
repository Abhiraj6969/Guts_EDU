"""Translate provider HTTP failures without recording private response bodies."""

import httpx

from app.resilience.remote import RemoteFailure


def classify(response: httpx.Response):
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    error = payload.get("error", {}) if isinstance(payload, dict) else {}
    details = error.get("details", []) if isinstance(error, dict) else []
    daily = False
    retry_after = response.headers.get("Retry-After")
    for detail in details if isinstance(details, list) else []:
        if not isinstance(detail, dict):
            continue
        for violation in detail.get("violations", []):
            if isinstance(violation, dict):
                identifier = str(violation.get("quotaId", "")).casefold().replace("_", "")
                daily |= "perday" in identifier or "daily" in identifier
        delay = detail.get("retryDelay")
        if retry_after is None and isinstance(delay, str) and delay.endswith("s"):
            try:
                retry_after = str(float(delay[:-1]))
            except ValueError:
                pass
    return RemoteFailure(response.status_code, retry_after=retry_after, daily=daily)
