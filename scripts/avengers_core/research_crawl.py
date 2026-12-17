"""Optional Crawl4AI (>=0.9.5) research plugin with SSRF guard, caching, citations, and quarantine."""

import hashlib
import ipaddress
import json
import os
import re
import socket
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime

from .contracts import ToolResult, resolve_state_dir
from .quarantine import quarantine_untrusted_text

CRAWL4AI_VENV_PY = os.path.expanduser(
    "~/.local/share/avengers-hq/crawl4ai-venv/bin/python"
)
ALLOWED_RESEARCH_HEROES = {
    "spiderman",
    "spider-man",
    "strange",
    "doctor-strange",
    "fury",
    "nick-fury",
}


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False, f"Blocked scheme: {parsed.scheme}"
    host = parsed.hostname or ""
    if not host or host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False, f"Blocked local host: {host}"
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, f"Blocked private/link-local IP: {ip}"
    except ValueError:
        try:
            resolved = socket.gethostbyname(host)
            ip = ipaddress.ip_address(resolved)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, f"Blocked resolved private IP: {resolved}"
        except OSError:
            pass
    return True, "ok"


def _strip_html(html: str) -> str:
    txt = re.sub(r"<(script|style)[^>]*>[\s\S]*?</\1>", " ", html, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _crawl_with_crawl4ai_venv(url: str, timeout_s: int = 20) -> str | None:
    if not os.path.isfile(CRAWL4AI_VENV_PY):
        return None
    code = (
        "import asyncio, sys\n"
        "from crawl4ai import AsyncWebCrawler\n"
        "async def run(u):\n"
        "    async with AsyncWebCrawler() as c:\n"
        "        r = await c.arun(url=u)\n"
        "        print((r.markdown or '')[:12000])\n"
        "asyncio.run(run(sys.argv[1]))\n"
    )
    r = subprocess.run(
        [CRAWL4AI_VENV_PY, "-c", code, url],
        check=False,
        text=True,
        capture_output=True,
        timeout=timeout_s,
    )
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    return None


def _crawl_urllib_fallback(url: str, timeout_s: int = 10) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "AvengersHQ-Research/1.0"})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = resp.read(200_000).decode("utf-8", errors="ignore")
    return _strip_html(raw)[:12000]


def crawl_and_cite(
    repo_root: str,
    url: str,
    hero: str = "spiderman",
    use_cache: bool = True,
    fetcher=None,
) -> ToolResult:
    """Crawl public URL, quarantine untrusted text, cache result, and attach URL + date citation."""
    if hero.lower() not in ALLOWED_RESEARCH_HEROES:
        return ToolResult(
            ok=False, error_code="TOOL_ROLE_DENIED", data=f"{hero} cannot run web crawl"
        )
    ok_u, reason = _is_safe_public_url(url)
    if not ok_u:
        return ToolResult(ok=False, error_code="SSRF_BLOCKED", data=reason)

    state_dir = resolve_state_dir(repo_root)
    cache_dir = os.path.join(state_dir, "research_cache")
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    cache_path = os.path.join(cache_dir, f"{key}.json")

    if use_cache and os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            cached = json.load(f)
        cached["cached"] = True
        return ToolResult(ok=True, data=cached)

    engine = "custom"
    if fetcher is not None:
        raw_text = fetcher(url)
    else:
        c4_txt = _crawl_with_crawl4ai_venv(url)
        if c4_txt is not None:
            raw_text = c4_txt
            engine = "crawl4ai"
        else:
            try:
                raw_text = _crawl_urllib_fallback(url)
                engine = "urllib_fallback"
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                return ToolResult(
                    ok=False, error_code="CRAWL_FAILED", retryable=True, data=str(exc)
                )

    q = quarantine_untrusted_text(raw_text)
    record = {
        "url": url,
        "date": datetime.now(UTC).strftime("%Y-%m-%d"),
        "hero": hero,
        "engine": engine,
        "cached": False,
        "injection_detected": q["injection_detected"],
        "secrets_redacted": q["secrets_redacted"],
        "excerpt": q["sanitized_text"][:4000],
        "untrusted_data": True,
        "shell_access": False,
        "credentials_access": False,
    }
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return ToolResult(ok=True, data=record)


def doctor_strange_verify(
    claims: list[dict], crawled_records: list[dict]
) -> ToolResult:
    """Verify research claims against crawled primary sources; mark unverifiable claims 'unknown'."""
    by_url = {r["url"]: r for r in crawled_records if r.get("url")}
    verified = []
    for c in claims:
        url = c.get("url", "")
        term = c.get("term", "")
        rec = by_url.get(url)
        if not rec or not term:
            verified.append(
                {"claim": c.get("claim", ""), "url": url, "status": "unknown"}
            )
        elif term.lower() in rec.get("excerpt", "").lower():
            verified.append(
                {
                    "claim": c.get("claim", ""),
                    "url": url,
                    "date": rec["date"],
                    "status": "verified",
                }
            )
        else:
            verified.append(
                {"claim": c.get("claim", ""), "url": url, "status": "unknown"}
            )
    return ToolResult(ok=True, data={"claims": verified})
