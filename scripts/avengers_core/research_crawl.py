"""Optional Crawl4AI (>=0.9.5) research plugin with IPv4/IPv6 + redirect SSRF guard, caching, citations, and quarantine."""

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
from datetime import UTC, datetime, timedelta

from .contracts import ToolResult, resolve_state_dir
from .quarantine import quarantine_untrusted_text

CRAWL4AI_VENV_PY = os.path.expanduser(
    "~/.local/share/avengers-hq/crawl4ai-venv/bin/python"
)
ALLOWED_RESEARCH_HEROES = {"spiderman", "strange", "cap"}


def _check_ip_public(ip_str: str) -> tuple[bool, str]:
    try:
        ip = ipaddress.ip_address(ip_str.split("%")[0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        cgnat = ipaddress.ip_network("100.64.0.0/10")
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
            or ip in cgnat
        ):
            return False, f"Blocked non-public IP: {ip}"
    except ValueError:
        return False, f"Invalid IP: {ip_str}"
    return True, str(ip)


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False, f"Blocked scheme: {parsed.scheme}"
    if parsed.username or parsed.password:
        return False, "Blocked URL userinfo"
    if parsed.port not in {None, 80, 443}:
        return False, f"Blocked port: {parsed.port}"
    host = parsed.hostname or ""
    if not host or host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False, f"Blocked local host: {host}"
    try:
        return _check_ip_public(host)
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(
            host,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
        if not infos:
            return False, f"DNS resolution returned no addresses for {host}"
        pinned = ""
        for info in infos:
            addr = info[4][0]
            ok_ip, msg = _check_ip_public(addr)
            if not ok_ip:
                return False, f"Blocked resolved IP ({addr}): {msg}"
            if not pinned:
                pinned = msg
        return True, pinned
    except OSError as exc:
        return False, f"DNS resolution failed (fail-closed): {exc}"


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ok_u, reason = _is_safe_public_url(newurl)
        if not ok_u:
            raise urllib.error.URLError(f"SSRF redirect blocked: {reason}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _strip_html(html: str) -> str:
    txt = re.sub(r"<(script|style)[^>]*>[\s\S]*?</\1>", " ", html, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _crawl_with_crawl4ai_venv(url: str, timeout_s: int = 30) -> str | None:
    if not os.path.isfile(CRAWL4AI_VENV_PY):
        return None
    ok_u, pinned_ip = _is_safe_public_url(url)
    if not ok_u:
        return None
    host = urllib.parse.urlparse(url).hostname or ""
    extra_args = (
        [f"--host-resolver-rules=MAP * ~NOTFOUND, MAP {host} {pinned_ip}"]
        if host and pinned_ip
        else []
    )
    code = (
        "import asyncio, json, sys\n"
        "from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig\n"
        "async def run(u, args_json):\n"
        "    bcfg = BrowserConfig(headless=True, verbose=False, extra_args=json.loads(args_json))\n"
        "    rcfg = CrawlerRunConfig(verbose=False)\n"
        "    async with AsyncWebCrawler(config=bcfg) as c:\n"
        "        r = await c.arun(url=u, config=rcfg)\n"
        "        print('__C4_JSON__' + json.dumps({'md': (r.markdown or '')[:24000]}))\n"
        "asyncio.run(run(sys.argv[1], sys.argv[2]))\n"
    )
    try:
        r = subprocess.run(
            [CRAWL4AI_VENV_PY, "-c", code, url, json.dumps(extra_args)],
            check=False,
            text=True,
            capture_output=True,
            timeout=timeout_s,
        )
        if r.returncode == 0:
            for line in reversed(r.stdout.splitlines()):
                if line.startswith("__C4_JSON__"):
                    md = json.loads(line[len("__C4_JSON__") :]).get("md", "").strip()
                    if md:
                        return md
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError):
        return None
    return None


def _crawl_urllib_fallback(url: str, timeout_s: int = 10) -> str:
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": "AvengersHQ-Research/1.0"})
    with opener.open(req, timeout=timeout_s) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if ctype and not any(t in ctype for t in ("text/", "json", "xml", "markdown")):
            raise ValueError(f"Unsupported Content-Type: {ctype}")
        raw = resp.read(250_000).decode("utf-8", errors="ignore")
    return _strip_html(raw)[:24000]


def _norm_url(u: str) -> str:
    p = urllib.parse.urlparse(u.strip())
    return urllib.parse.urlunparse(
        (p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.params, p.query, "")
    )


def crawl_and_cite(
    repo_root: str,
    url: str,
    hero: str = "spiderman",
    use_cache: bool = True,
    max_age_days: int = 7,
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
    key = hashlib.sha256(_norm_url(url).encode("utf-8")).hexdigest()[:16]
    cache_path = os.path.join(cache_dir, f"{key}.json")

    if use_cache and os.path.exists(cache_path):
        try:
            with open(cache_path, encoding="utf-8") as f:
                cached = json.load(f)
            cdate = datetime.strptime(
                cached.get("date", "1970-01-01"), "%Y-%m-%d"
            ).replace(tzinfo=UTC)
            if datetime.now(UTC) - cdate <= timedelta(days=max_age_days):
                cached["cached"] = True
                return ToolResult(ok=True, data=cached)
        except (OSError, json.JSONDecodeError, ValueError):
            pass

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
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                return ToolResult(
                    ok=False, error_code="CRAWL_FAILED", retryable=True, data=str(exc)
                )

    if not raw_text or not raw_text.strip():
        return ToolResult(
            ok=False,
            error_code="EMPTY_CONTENT",
            retryable=True,
            data="Crawled page returned empty text",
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
        "content": q["sanitized_text"][:24000],
        "untrusted_data": True,
        "shell_access": False,
        "credentials_access": False,
    }
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return ToolResult(ok=True, data=record)


_NEGATION_RE = re.compile(
    r"\b(not|no|never|neither|nor|without|cannot|can't|won't|don't|doesn't|didn't|"
    r"isn't|aren't|deprecated|removed|unsupported|disabled|false|fails?|lacks?|prohibited)\b",
    re.IGNORECASE,
)


def doctor_strange_verify(
    claims: list[dict], crawled_records: list[dict]
) -> ToolResult:
    """Verify claims using 2-sentence windowed co-occurrence, quote spans, and polarity."""
    by_url = {_norm_url(r["url"]): r for r in crawled_records if r.get("url")}
    verified = []
    for c in claims:
        url = c.get("url", "")
        terms = [
            t for t in (c.get("terms") or ([c["term"]] if c.get("term") else [])) if t
        ]
        expected_pol = c.get("expected_polarity", "positive")
        rec = by_url.get(_norm_url(url))
        raw_txt = (rec or {}).get("content") or (rec or {}).get("excerpt", "")
        if not rec or not terms or not raw_txt.strip():
            verified.append(
                {
                    "claim": c.get("claim", ""),
                    "url": url,
                    "status": "unknown",
                    "quote_span": None,
                }
            )
            continue
        sents = re.split(r"(?<=[.!?])\s+|\n+", re.sub(r"\s+", " ", raw_txt).strip())
        matched_win = None
        for idx in range(len(sents)):
            win = " ".join(sents[idx : idx + 2])[:400]
            win_low = win.lower()
            if all(t.lower() in win_low for t in terms):
                matched_win = win
                break
        if matched_win is None:
            verified.append(
                {
                    "claim": c.get("claim", ""),
                    "url": url,
                    "status": "unknown",
                    "quote_span": None,
                }
            )
            continue
        neg_hits = len(_NEGATION_RE.findall(matched_win))
        source_pol = "negative" if neg_hits % 2 == 1 else "positive"
        status = "verified" if source_pol == expected_pol else "contradicted"
        verified.append(
            {
                "claim": c.get("claim", ""),
                "url": url,
                "date": rec["date"],
                "status": status,
                "polarity": "supports" if status == "verified" else "contradicts",
                "quote_span": matched_win[:280],
            }
        )
    return ToolResult(ok=True, data={"claims": verified})
