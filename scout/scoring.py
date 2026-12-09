"""Transparent momentum scoring and plain-English risk flags.

Every number here is a published rule, not a black box: the methodology
section of the dashboard prints these same thresholds.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class TokenSnapshot:
    name: str
    symbol: str
    address: str = ""                 # Solana mint / contract address
    pool_address: str = ""
    price_usd: float | None = None
    price_change_24h: float | None = None   # percent
    price_change_1h: float | None = None    # percent
    volume_24h_usd: float | None = None
    liquidity_usd: float | None = None      # pool reserve / liquidity
    market_cap_usd: float | None = None
    fdv_usd: float | None = None
    holders: int | None = None
    txns_24h: int | None = None
    pool_age_hours: float | None = None
    sparkline: list[float] = field(default_factory=list)


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def momentum_score(t: TokenSnapshot) -> dict:
    """0-100 score from four capped, explainable components (25 pts each).

    1. Turnover: 24h volume relative to pool liquidity (activity vs depth).
    2. Price move: absolute 24h change, capped at 100% (direction shown
       separately; a big move either way means the token is active).
    3. Depth: log-scaled liquidity, $1k -> 0 pts, $1M -> full points.
    4. Participation: log-scaled 24h transaction count, 10 -> 0, 10k -> full.
    Missing inputs score 0 for that component and are reported, never guessed.
    """
    parts: dict[str, float | None] = {}

    if t.volume_24h_usd is not None and t.liquidity_usd:
        turnover = t.volume_24h_usd / t.liquidity_usd
        parts["turnover"] = round(25 * _clamp(turnover / 3.0), 1)  # 3x = full
    else:
        parts["turnover"] = None

    if t.price_change_24h is not None:
        parts["price_move"] = round(25 * _clamp(abs(t.price_change_24h) / 100.0), 1)
    else:
        parts["price_move"] = None

    if t.liquidity_usd:
        parts["depth"] = round(
            25 * _clamp((math.log10(t.liquidity_usd) - 3) / 3.0), 1)
    else:
        parts["depth"] = None

    if t.txns_24h:
        parts["participation"] = round(
            25 * _clamp((math.log10(t.txns_24h) - 1) / 3.0), 1)
    else:
        parts["participation"] = None

    total = round(sum(v for v in parts.values() if v is not None), 1)
    return {"total": total, "components": parts,
            "max_possible": 25 * sum(1 for v in parts.values() if v is not None)}


def risk_flags(t: TokenSnapshot) -> list[dict]:
    """Rule-based flags. Severity: high / medium / info. Plain English only."""
    flags: list[dict] = []

    def add(sev: str, title: str, why: str) -> None:
        flags.append({"severity": sev, "title": title, "explanation": why})

    if t.liquidity_usd is not None:
        if t.liquidity_usd < 10_000:
            add("high", "Very thin liquidity",
                f"Only about ${t.liquidity_usd:,.0f} sits in the pool. Even a "
                "small sell order can crash the price, and exiting may be hard.")
        elif t.liquidity_usd < 50_000:
            add("medium", "Thin liquidity",
                f"About ${t.liquidity_usd:,.0f} in the pool. Prices can swing "
                "sharply on modest trades.")
    else:
        add("medium", "Liquidity unknown",
            "CoinGecko did not report pool liquidity for this token, so exit "
            "depth cannot be judged.")

    if t.price_change_24h is not None and abs(t.price_change_24h) >= 50:
        direction = "up" if t.price_change_24h > 0 else "down"
        add("high", f"Extreme 24h move ({direction} {abs(t.price_change_24h):.0f}%)",
            "Moves this large in a day often reverse just as fast. Chasing "
            "them is how most long-tail losses happen.")
    elif t.price_change_24h is not None and abs(t.price_change_24h) >= 25:
        add("medium", f"Large 24h move ({t.price_change_24h:+.0f}%)",
            "Well above normal daily volatility; expect continued swings.")

    if (t.volume_24h_usd is not None and t.liquidity_usd
            and t.volume_24h_usd / t.liquidity_usd >= 5):
        add("medium", "Volume is many times the liquidity",
            "24h volume is at least 5x the pool size. That can mean genuine "
            "frenzy, wash trading, or both.")

    cap = t.market_cap_usd or t.fdv_usd
    if cap is not None and cap < 100_000:
        add("high", "Tiny market cap",
            f"Valued under $100k (about ${cap:,.0f}). A handful of wallets "
            "can move or abandon this token at any time.")
    elif cap is not None and cap < 1_000_000:
        add("medium", "Small market cap",
            f"Valued around ${cap:,.0f}. Still small enough for single "
            "traders to dominate the price.")

    if t.holders is not None and t.holders < 100:
        add("high", "Very few holders",
            f"Only about {t.holders} holders. If a few sell, there may be "
            "nobody left to buy.")
    elif t.holders is not None and t.holders < 500:
        add("medium", "Few holders",
            f"About {t.holders} holders; ownership is likely concentrated.")

    if t.pool_age_hours is not None and t.pool_age_hours < 24:
        add("high", "Pool is less than a day old",
            "Brand-new pools are where rug pulls and copycat tokens live. "
            "Verify the contract address from the project's own channels.")
    elif t.pool_age_hours is not None and t.pool_age_hours < 24 * 7:
        add("medium", "Pool is under a week old",
            "New pools have no track record; early liquidity can vanish.")

    if not t.address:
        add("medium", "No contract address listed",
            "Without a verified mint address you cannot confirm you are "
            "looking at the real token rather than a copycat.")

    if not flags:
        add("info", "No rule-based flags triggered",
            "That is not a safety guarantee — it only means none of the "
            "published thresholds above were crossed.")
    return flags


def why_moving(t: TokenSnapshot) -> str:
    """Template explainer built only from the numbers on the card."""
    bits: list[str] = []
    if t.price_change_24h is not None:
        bits.append(f"price is {t.price_change_24h:+.1f}% in 24h")
    if t.price_change_1h is not None and abs(t.price_change_1h) >= 5:
        bits.append(f"with {t.price_change_1h:+.1f}% of that in the last hour")
    if t.volume_24h_usd is not None:
        bits.append(f"on ${t.volume_24h_usd:,.0f} of 24h volume")
    if t.volume_24h_usd is not None and t.liquidity_usd:
        turnover = t.volume_24h_usd / t.liquidity_usd
        if turnover >= 2:
            bits.append(f"— volume is {turnover:.1f}x the pool liquidity, "
                        "so trading is intense relative to depth")
        elif turnover <= 0.2:
            bits.append("— volume is small relative to pool liquidity, "
                        "so the move happened on light trading")
    if t.txns_24h:
        bits.append(f"across {t.txns_24h:,} transactions")
    if not bits:
        return ("Not enough data reported to explain this token's movement. "
                "Treat missing data itself as a risk signal.")
    sentence = ", ".join(bits)
    return sentence[0].upper() + sentence[1:] + "."


def enrich(t: TokenSnapshot) -> dict:
    """Full JSON-ready card for the dashboard."""
    return {
        "name": t.name, "symbol": t.symbol, "address": t.address,
        "pool_address": t.pool_address, "price_usd": t.price_usd,
        "price_change_24h": t.price_change_24h,
        "price_change_1h": t.price_change_1h,
        "volume_24h_usd": t.volume_24h_usd,
        "liquidity_usd": t.liquidity_usd,
        "market_cap_usd": t.market_cap_usd, "fdv_usd": t.fdv_usd,
        "holders": t.holders, "txns_24h": t.txns_24h,
        "pool_age_hours": t.pool_age_hours, "sparkline": t.sparkline,
        "score": momentum_score(t), "risk_flags": risk_flags(t),
        "why_moving": why_moving(t),
        "explorer_url": (f"https://solscan.io/token/{t.address}"
                         if t.address else None),
    }
