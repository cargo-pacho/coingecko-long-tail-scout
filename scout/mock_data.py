"""Clearly-labelled sample data for demo mode (no API key present).

Every token here is fictional. The dashboard shows a permanent
"DEMO MODE — sample data" banner whenever this module is the source,
so judges can run the app instantly without mistaking it for live data.
"""
from .scoring import TokenSnapshot

SAMPLE_TOKENS = [
    TokenSnapshot(
        name="Sample Cat Coin", symbol="SCAT", address="SampleMint1111111111111111111111111111111",
        pool_address="SamplePool1111111111111111111111111111111",
        price_usd=0.00042, price_change_24h=86.0, price_change_1h=12.0,
        volume_24h_usd=412_000, liquidity_usd=38_000, market_cap_usd=420_000,
        holders=1_240, txns_24h=8_400, pool_age_hours=30,
        sparkline=[1, 1.1, 1.05, 1.3, 1.6, 1.5, 1.86]),
    TokenSnapshot(
        name="Demo Stable Yield", symbol="DSY", address="SampleMint2222222222222222222222222222222",
        pool_address="SamplePool2222222222222222222222222222222",
        price_usd=1.002, price_change_24h=0.2, price_change_1h=0.0,
        volume_24h_usd=95_000, liquidity_usd=2_400_000, market_cap_usd=18_000_000,
        holders=9_800, txns_24h=1_150, pool_age_hours=24 * 180,
        sparkline=[1, 1, 1.001, 0.999, 1.002, 1.001, 1.002]),
    TokenSnapshot(
        name="Example Rocket", symbol="EXR", address="",
        pool_address="SamplePool3333333333333333333333333333333",
        price_usd=0.0071, price_change_24h=-63.0, price_change_1h=-18.0,
        volume_24h_usd=260_000, liquidity_usd=6_500, market_cap_usd=71_000,
        holders=64, txns_24h=2_900, pool_age_hours=9,
        sparkline=[2.7, 2.4, 1.9, 1.4, 1.1, 0.9, 1.0]),
    TokenSnapshot(
        name="Placeholder DeFi", symbol="PLD", address="SampleMint4444444444444444444444444444444",
        pool_address="SamplePool4444444444444444444444444444444",
        price_usd=0.84, price_change_24h=14.5, price_change_1h=1.2,
        volume_24h_usd=180_000, liquidity_usd=640_000, market_cap_usd=6_200_000,
        holders=3_450, txns_24h=2_050, pool_age_hours=24 * 60,
        sparkline=[0.73, 0.75, 0.74, 0.78, 0.81, 0.80, 0.84]),
    TokenSnapshot(
        name="Mock Gaming Gem", symbol="MGG", address="SampleMint5555555555555555555555555555555",
        pool_address="SamplePool5555555555555555555555555555555",
        price_usd=0.021, price_change_24h=31.0, price_change_1h=4.0,
        volume_24h_usd=58_000, liquidity_usd=22_000, market_cap_usd=890_000,
        holders=410, txns_24h=940, pool_age_hours=24 * 5,
        sparkline=[0.016, 0.017, 0.016, 0.019, 0.020, 0.019, 0.021]),
]

SAMPLE_WALLET = {
    "address": "demo",
    "demo": True,
    "holdings": [
        {"mint": "SampleMint1111111111111111111111111111111", "ui_amount": 125_000.0},
        {"mint": "SampleMint4444444444444444444444444444444", "ui_amount": 320.5},
    ],
}
