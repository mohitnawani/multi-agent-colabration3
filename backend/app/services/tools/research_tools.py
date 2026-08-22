"""Role-specific tools for agents (Assignment 3.1).

Each tool is a plain Python function wrapped with LangChain's `@tool`
decorator — that turns it into a StructuredTool the LLM can see and call.
Agents only get the tools that match their role: an Agent config carries a
`tools` list of names, and `get_tools(names)` maps names to tool objects.
"""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

import httpx
from langchain_core.tools import tool

from app.config import settings


def _is_private_or_loopback_host(hostname: str) -> bool:
    """Return True if the hostname resolves to a private/rfc1918/link-local/ULA address."""
    try:
        addr = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return True  # Cannot resolve — reject

    for _, _, _, _, sockaddr in addr:
        if sockaddr is None:
            continue
        # IPv4
        if len(sockaddr) >= 2:
            ip = sockaddr[0]
            try:
                ip4 = ipaddress.ip_address(ip)
                if ip4.is_private or ip4.is_loopback or ip4.is_link_local:
                    return True
                if ip4.version == 4:
                    # RFC 1918 blocks
                    if ip4 in ipaddress.ip_network("10.0.0.0/8"):
                        return True
                    if ip4 in ipaddress.ip_network("172.16.0.0/12"):
                        return True
                    if ip4 in ipaddress.ip_network("192.168.0.0/16"):
                        return True
            except ValueError:
                pass
        # IPv6
        try:
            ip6 = ipaddress.ip_address(ip)
            if ip6.is_loopback or ip6.is_link_local:
                return True
            if ip6.is_private or ip6 in ipaddress.ip_network("fc00::/7"):
                return True
        except ValueError:
            pass
    return False


def _validate_url(url: str) -> str | None:
    """Validate URL against SSRF rules. Returns None if valid, or an error message string if invalid."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return f"[page_reader: unsupported scheme '{parsed.scheme}'. Only http/https are allowed.]"
    if not parsed.hostname:
        return "[page_reader: URL missing hostname.]"
    if _is_private_or_loopback_host(parsed.hostname):
        return f"[page_reader: request to private/loopback/link-local host '{parsed.hostname}' denied.]"
    return None


@tool
def web_search(query: str, max_results: int = 3) -> str:
    """Search the web via Tavily. Returns formatted, human-readable results."""
    if not settings.tavily_api_key:
        return "[web_search disabled: TAVILY_API_KEY not set in .env]"

    payload = {
        "api_key": settings.tavily_api_key,
        "query": query,
        "max_results": max_results,
    }
    response = httpx.post("https://api.tavily.com/search", json=payload, timeout=20)
    response.raise_for_status()
    results = response.json().get("results", [])

    if not results:
        return "No results found."

    lines = []
    for r in results:
        lines.append(f"- {r.get('title')}\n  {r.get('url')}\n  {r.get('content', '')[:200]}")
    return "\n".join(lines)


@tool
def page_reader(url: str, max_chars: int = 2000) -> str:
    """Fetch a web page and return its visible text (stripped of HTML)."""
    validation_error = _validate_url(url)
    if validation_error:
        return validation_error

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    try:
        response = httpx.get(
            url, timeout=10, follow_redirects=False, headers=headers
        )
        # Re-check redirects manually — reject if any redirect goes to a private host
        for _ in range(10):
            if response.is_redirect:
                location = response.headers.get("Location", "")
                loc_parsed = urlparse(location)
                if loc_parsed.scheme not in ("http", "https"):
                    return "[page_reader: redirect to non-http/https scheme denied.]"
                if not loc_parsed.hostname:
                    return "[page_reader: redirect missing hostname.]"
                loc_err = _is_private_or_loopback_host(loc_parsed.hostname)
                if loc_err:
                    return f"[page_reader: redirect to private/loopback/link-local host denied.]"
                response = httpx.get(location, timeout=10, follow_redirects=False, headers=headers)
            else:
                break
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        return f"[page_reader: could not fetch {url} — HTTP {e.response.status_code}. Use the search snippet or pick a different source.]"
    except httpx.HTTPError as e:
        return f"[page_reader: could not fetch {url} — {e.__class__.__name__}. Use the search snippet or pick a different source.]"

    if len(response.text) > 10_000:
        return f"[page_reader: response too large (>{10_000} chars, got {len(response.text)}).]"

    text = response.text
    text = re.sub(r"<script.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


@tool
def note_taker(note: str) -> str:
    """Capture a note into the agent's working memory for the task."""
    return f"[note] {note}"


TOOL_REGISTRY: dict[str, tool] = {
    "web_search": web_search,
    "page_reader": page_reader,
    "note_taker": note_taker,
}


def get_tools(names: list[str]) -> list[tool]:
    """Map tool names from an Agent config to their tool objects."""
    return [TOOL_REGISTRY[n] for n in names if n in TOOL_REGISTRY]


if __name__ == "__main__":
    print("=== web_search demo ===")
    print(web_search.invoke({"query": "AI in healthcare statistics 2026"}))
    print("\n=== get_tools demo ===")
    print("Researcher tools:", [t.name for t in get_tools(["web_search", "page_reader", "note_taker"])])
    print("Writer tools:    ", [t.name for t in get_tools(["draft_writer"])])