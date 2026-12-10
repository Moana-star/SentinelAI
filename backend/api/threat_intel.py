"""Provider adapters for explicitly requested threat-intelligence lookups.

No provider result is generated when credentials are absent. Only a fixed,
trusted VirusTotal API host is contacted; caller-supplied URLs are never fetched.
"""
import hashlib
import ipaddress
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class ThreatIntelUnavailable(Exception):
    pass


class ThreatIntelProviderError(Exception):
    pass


def validate_indicator(indicator_type, indicator):
    value = str(indicator or "").strip()
    if not value or len(value) > 2048 or any(ord(ch) < 32 for ch in value):
        raise ValueError("Indicator must be 1-2048 printable characters.")
    if indicator_type == "ipv4":
        try:
            parsed = ipaddress.ip_address(value)
        except ValueError as exc:
            raise ValueError("A valid IP address is required.") from exc
        if parsed.version != 4 or not parsed.is_global:
            raise ValueError("Only globally routable IPv4 indicators can be queried.")
        return value
    if indicator_type == "domain":
        value = value.rstrip(".").lower()
        if len(value) > 253 or not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", value):
            raise ValueError("A valid fully-qualified domain name is required.")
        return value
    if indicator_type == "file_hash":
        value = value.lower()
        if not re.fullmatch(r"(?:[a-f0-9]{32}|[a-f0-9]{40}|[a-f0-9]{64})", value):
            raise ValueError("File hash must be MD5, SHA-1 or SHA-256 hexadecimal.")
        return value
    if indicator_type == "url":
        if not value.startswith(("http://", "https://")) or len(value) > 2048:
            raise ValueError("Only absolute HTTP(S) URLs can be submitted as indicators.")
        return value
    raise ValueError("Unsupported indicator type.")


def enrich_with_virustotal(indicator_type, indicator):
    api_key = os.getenv("VIRUSTOTAL_API_KEY", "").strip()
    if not api_key:
        raise ThreatIntelUnavailable("VirusTotal enrichment is not configured. Set VIRUSTOTAL_API_KEY in the hosting environment.")
    if indicator_type == "url":
        resource = "urls/" + __import__("base64").urlsafe_b64encode(indicator.encode()).decode().rstrip("=")
    else:
        resource = {
            "ipv4": "ip_addresses/",
            "domain": "domains/",
            "file_hash": "files/",
        }[indicator_type] + quote(indicator, safe="")
    request = Request(
        "https://www.virustotal.com/api/v3/" + resource,
        headers={"x-apikey": api_key, "Accept": "application/json", "User-Agent": "SentinelAI/1.0"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=12) as response:  # nosec B310 -- fixed HTTPS provider host; caller input is only a validated path identifier.
            payload = json.loads(response.read(1_000_000).decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            return {"verdict": "not_found", "confidence": None, "summary": {"message": "Provider has no record for this indicator."}, "source_url": ""}
        if exc.code == 429:
            raise ThreatIntelProviderError("The intelligence provider rate limit was reached.") from exc
        raise ThreatIntelProviderError(f"Intelligence provider returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, ValueError, UnicodeDecodeError) as exc:
        raise ThreatIntelProviderError("The intelligence provider could not be reached or returned invalid data.") from exc

    attributes = payload.get("data", {}).get("attributes", {})
    stats = attributes.get("last_analysis_stats") or {}
    malicious = int(stats.get("malicious", 0) or 0)
    suspicious = int(stats.get("suspicious", 0) or 0)
    harmless = int(stats.get("harmless", 0) or 0)
    undetected = int(stats.get("undetected", 0) or 0)
    total = malicious + suspicious + harmless + undetected
    confidence = round(100 * (malicious + suspicious) / total) if total else None
    verdict = "malicious" if malicious else ("suspicious" if suspicious else ("no_detections" if total else "unrated"))
    return {
        "verdict": verdict,
        "confidence": confidence,
        "source_url": "https://www.virustotal.com/gui/search/" + quote(indicator, safe=""),
        "summary": {
            "provider": "VirusTotal",
            "analysis_stats": {"malicious": malicious, "suspicious": suspicious, "harmless": harmless, "undetected": undetected},
            "reputation": attributes.get("reputation"),
            "last_analysis_date": attributes.get("last_analysis_date"),
            "provider_permalink": payload.get("data", {}).get("links", {}).get("self"),
            "indicator_fingerprint": hashlib.sha256(indicator.encode()).hexdigest(),
        },
    }
