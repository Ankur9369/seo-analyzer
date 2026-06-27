"""
Core web crawler: fetches a URL with proper headers, handles redirects, SSL, and timeouts.
"""
import aiohttp
import asyncio
import ssl
import certifi
from urllib.parse import urljoin, urlparse


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; SEOAnalyzerBot/1.0; +https://github.com/seoanalyzer)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


async def fetch_url(url: str, timeout: int = 20) -> dict:
    """
    Fetch a URL and return metadata about the response.
    Returns dict with: html, status_code, final_url, redirect_chain, headers, ssl_valid, response_time_ms
    """
    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(ssl=ssl_ctx)
    redirect_chain = []
    ssl_valid = True
    ssl_error = None

    timeout_obj = aiohttp.ClientTimeout(total=timeout)

    try:
        async with aiohttp.ClientSession(
            connector=connector,
            timeout=timeout_obj,
            headers=HEADERS,
        ) as session:
            import time
            start = time.monotonic()
            async with session.get(url, allow_redirects=True, max_redirects=10) as resp:
                elapsed = int((time.monotonic() - start) * 1000)
                html = await resp.text(errors="replace")
                final_url = str(resp.url)
                resp_headers = dict(resp.headers)

                # Capture redirect history
                for hist in resp.history:
                    redirect_chain.append({
                        "url": str(hist.url),
                        "status": hist.status,
                    })

                return {
                    "html": html,
                    "status_code": resp.status,
                    "final_url": final_url,
                    "redirect_chain": redirect_chain,
                    "headers": resp_headers,
                    "ssl_valid": ssl_valid,
                    "ssl_error": ssl_error,
                    "response_time_ms": elapsed,
                    "error": None,
                }

    except aiohttp.ClientSSLError as e:
        ssl_valid = False
        ssl_error = str(e)
        # Retry without SSL verification to still get HTML
        try:
            async with aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(ssl=False),
                timeout=timeout_obj,
                headers=HEADERS,
            ) as session:
                import time
                start = time.monotonic()
                async with session.get(url, allow_redirects=True) as resp:
                    elapsed = int((time.monotonic() - start) * 1000)
                    html = await resp.text(errors="replace")
                    return {
                        "html": html,
                        "status_code": resp.status,
                        "final_url": str(resp.url),
                        "redirect_chain": redirect_chain,
                        "headers": dict(resp.headers),
                        "ssl_valid": False,
                        "ssl_error": ssl_error,
                        "response_time_ms": elapsed,
                        "error": None,
                    }
        except Exception as e2:
            return {"error": f"SSL error + fallback failed: {e2}", "ssl_valid": False, "ssl_error": ssl_error}

    except asyncio.TimeoutError:
        return {"error": "Request timed out", "ssl_valid": None}
    except Exception as e:
        return {"error": str(e), "ssl_valid": None}


async def fetch_text_resource(url: str, timeout: int = 10) -> str | None:
    """Fetch a plain-text resource (robots.txt, sitemap.xml), return text or None."""
    try:
        ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=ssl_ctx),
            timeout=aiohttp.ClientTimeout(total=timeout),
            headers=HEADERS,
        ) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status == 200:
                    return await resp.text(errors="replace")
    except Exception:
        pass
    return None
