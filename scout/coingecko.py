"""CoinGecko onchain data layer (Solana pools/tokens) with caching.

Uses CoinGecko's onchain endpoints (the GeckoTerminal-powered API):
  GET /onchain/networks/solana/trending_pools
  GET /onchain/networks/solana/new_pools
Analyst/paid plans use https://pro-api.coingecko.com/api/v3 with the
x-cg-pro-api-key header; the free demo key uses api.coingecko.com with
x-cg-demo-api-key. Set COINGECKO_API_BASE / COINGECKO_KEY_TYPE to switch.
The key is read from the environment only — never hardcode it.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from .scoring import TokenSnapshot

CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "300"))
_cache: dict[str, tuple[float, object]] = {}


class CoinGeckoError(Exception):
    pass


def api_key() -> str | None:
    return os.environ.get("COINGECKO_API_KEY") or None


def _base_and_header() -> tuple[str, dict[str, str]]:
    key = api_key()
    key_type = os.environ.get("COINGECKO_KEY_TYPE", "pro").lower()
    base = os.environ.get("COINGECKO_API_BASE") or (
        "https://api.coingecko.com/api/v3" if key_type == "demo"
        else "https://pro-api.coingecko.com/api/v3")
    header = "x-cg-demo-api-key" if key_type == "demo" else "x-cg-pro-api-key"
    return base.rstrip("/"), {header: key or "", "accept": "application/json"}


def _get(path: str) -> dict:
    now = time.time()
    if path in _cache and now - _cache[path][0] < CACHE_TTL_SECONDS:
        return _cache[path][1]  # type: ignore[return-value]
    base, headers = _base_and_header()
    req = urllib.request.Request(base + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if path in _cache:  # serve stale rather than blank on rate limits
            return _cache[path][1]  # type: ignore[return-value]
        raise CoinGeckoError(f"CoinGecko HTTP {e.code} for {path}") from e
    except Exception as e:  # network, JSON, timeout
        if path in _cache:
            return _cache[path][1]  # type: ignore[return-value]
        raise CoinGeckoError(f"CoinGecko request failed: {e}") from e
    _cache[path] = (now, data)
    return data


def _f(value) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _pool_age_hours(created_at: str | None) -> float | None:
    if not created_at:
        return None
    try:
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt).total_seconds() / 3600
    except ValueError:
        return None


def _parse_pool(item: dict, included: dict[str, dict]) -> TokenSnapshot:
    attr = item.get("attributes", {})
    rel = item.get("relationships", {})
    base_id = (rel.get("base_token", {}).get("data", {}) or {}).get("id", "")
    token = included.get(base_id, {}).get("attributes", {})
    # ids look like "solana_<mint address>"
    mint = base_id.split("_", 1)[1] if "_" in base_id else token.get("address", "")
    name = attr.get("name", "Unknown pool")
    symbol = token.get("symbol") or name.split("/")[0].strip()
    txns = (attr.get("transactions", {}) or {}).get("h24", {}) or {}
    changes = attr.get("price_change_percentage", {}) or {}
    volumes = attr.get("volume_usd", {}) or {}
    return TokenSnapshot(
        name=token.get("name") or name,
        symbol=symbol,
        address=mint or "",
        pool_address=attr.get("address", ""),
        price_usd=_f(attr.get("base_token_price_usd")),
        price_change_24h=_f(changes.get("h24")),
        price_change_1h=_f(changes.get("h1")),
        volume_24h_usd=_f(volumes.get("h24")),
        liquidity_usd=_f(attr.get("reserve_in_usd")),
        market_cap_usd=_f(attr.get("market_cap_usd")),
        fdv_usd=_f(attr.get("fdv_usd")),
        holders=None,  # filled by token-info enrichment when available
        txns_24h=(int(txns.get("buys", 0)) + int(txns.get("sells", 0)))
                 if txns else None,
        pool_age_hours=_pool_age_hours(attr.get("pool_created_at")),
    )


def _enrich(snap: TokenSnapshot) -> TokenSnapshot:
    """Best-effort holder count + hourly sparkline; failures leave gaps."""
    if snap.address:
        try:
            info = _get(f"/onchain/networks/solana/tokens/{snap.address}/info")
            holders = (info.get("data", {}).get("attributes", {})
                       .get("holders") or {})
            if holders.get("count") is not None:
                snap.holders = int(holders["count"])
        except Exception:
            pass
    if snap.pool_address:
        try:
            ohlcv = _get(f"/onchain/networks/solana/pools/{snap.pool_address}"
                         "/ohlcv/hour?aggregate=1&limit=24")
            rows = (ohlcv.get("data", {}).get("attributes", {})
                    .get("ohlcv_list") or [])
            closes = [float(r[4]) for r in sorted(rows, key=lambda r: r[0])
                      if len(r) > 4 and r[4] is not None]
            if len(closes) >= 2:
                snap.sparkline = closes
        except Exception:
            pass
    return snap


def fetch_solana_board(limit: int = 20) -> list[TokenSnapshot]:
    """Trending + new Solana pools, de-duplicated by pool address."""
    pools: dict[str, TokenSnapshot] = {}
    for path in ("/onchain/networks/solana/trending_pools?page=1&include=base_token",
                 "/onchain/networks/solana/new_pools?page=1&include=base_token"):
        data = _get(path)
        included = {i["id"]: i for i in data.get("included", []) if "id" in i}
        for item in data.get("data", []):
            snap = _parse_pool(item, included)
            if snap.pool_address and snap.pool_address not in pools:
                pools[snap.pool_address] = snap
    board = list(pools.values())[:limit]
    if os.environ.get("COINGECKO_ENRICH", "1") != "0":
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            board = list(pool.map(_enrich, board))
    return board
