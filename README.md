# 🔭 Long-Tail Scout

**▶ Live demo:** https://long-tail-scout.onrender.com (free tier, first load may take 30-60s to wake)

**Solana long-tail tokens with a momentum score *and* plain-English risk flags —
before you ever connect a wallet.**

Thousands of Solana tokens launch every week. Most tools just shout about price.
Long-Tail Scout surfaces trending and newly active Solana pools from CoinGecko
data, ranks them with a fully transparent momentum score, and pairs every token
with rule-based risk warnings ("Very thin liquidity", "Pool is less than a day
old", "Extreme 24h move") plus a "why is this moving?" explainer generated only
from the numbers on the card.

Built for the **CoinGecko Long Tail Hackathon** (Superteam Earn, Analytics,
Data & Media track). Analytics and education only — **not financial advice**.

## Run it (30 seconds, no dependencies)

Requires Python 3.10+. No packages to install — stdlib only.

```bash
# Demo mode: fictional sample data, clearly banner-labelled in the UI
python3 app.py
# open http://localhost:8000

# Live mode with CoinGecko data
export COINGECKO_API_KEY="your-key"      # Analyst/paid key
python3 app.py

# Free demo key instead:
export COINGECKO_API_KEY="your-demo-key"
export COINGECKO_KEY_TYPE=demo
python3 app.py
```

Try the wallet watch with the address `demo` to see overlap highlighting
without a real wallet.

## How the CoinGecko API is used

- **Onchain Solana pools**: `GET /onchain/networks/solana/trending_pools` and
  `GET /onchain/networks/solana/new_pools` (CoinGecko's GeckoTerminal-powered
  onchain API, with `include=base_token`) provide pool price, 1h/24h price
  change, 24h volume, reserve (liquidity) in USD, market cap / FDV,
  transaction counts and pool creation time, plus the base token's name,
  symbol and Solana mint address.
- **Holder counts**: `GET /onchain/networks/solana/tokens/{address}/info`
  provides the holder count used by the concentration risk flags.
- **Sparklines**: `GET /onchain/networks/solana/pools/{pool}/ohlcv/hour`
  provides 24 hourly closes per pool. Enrichment is best-effort and parallel;
  set `COINGECKO_ENRICH=0` to skip it.
- The API key stays **server-side** (environment variable only, never in the
  browser, never committed — see `.env.example`).
- Responses are **cached for 5 minutes** (configurable) and stale cache is
  served on rate-limit errors instead of a blank board.
- Paid/Analyst plans use `pro-api.coingecko.com` with `x-cg-pro-api-key`;
  the free demo key uses `api.coingecko.com` with `x-cg-demo-api-key`.
- Attribution is shown in the app footer: "Data by CoinGecko API".

## How Solana is used

- The board is **Solana-only**: every token shows its Solana mint address with
  a Solscan explorer link so users can verify they are looking at the real
  token, not a copycat.
- **Read-only wallet watch**: paste a public Solana address and the backend
  calls `getTokenAccountsByOwner` (JSON-RPC, `jsonParsed`) against a public
  RPC endpoint to list its token accounts, then highlights overlaps with the
  board. No wallet connection, no signing, no seed phrase — ever. That is the
  safety story: you can check exposure without giving a website any power.

## Methodology (no black box)

**Momentum score 0–100** = four capped components of 25 points each:
turnover (24h volume ÷ liquidity, full at 3×), price move (absolute 24h
change, capped at 100%), depth (log-scaled liquidity, $1k→0, $1M→25),
participation (log-scaled 24h transactions, 10→0, 10k→25). Missing data
scores 0 for that component and is displayed as missing — never guessed.

**Risk flags** are published thresholds: liquidity < $10k / $50k, 24h move
beyond ±50% / ±25%, volume ≥ 5× liquidity, market cap < $100k / $1M,
holders < 100 / 500, pool age < 1 day / 1 week, missing contract address.

## Project layout

```
app.py               stdlib HTTP server + JSON API (/api/board, /api/wallet)
scout/coingecko.py   CoinGecko onchain client, caching, pool parsing
scout/scoring.py     momentum score, risk flags, "why is this moving?"
scout/solana.py      read-only wallet watch via Solana JSON-RPC
scout/mock_data.py   fictional sample data for demo mode
static/index.html    single-page dashboard (no build step)
tests/               unit tests for scoring/risk/address logic
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Demo mode vs live mode

Without `COINGECKO_API_KEY` the app runs on fictional sample tokens and shows
a permanent "DEMO MODE — sample data" banner, so anyone can evaluate the
product instantly. With a key, the same UI renders live CoinGecko Solana data.

## Future work

Watchlist with shareable links, score history from cached snapshots, and
alerts. Deliberately **not**
planned: trading/swap execution, price predictions, or yield promises.

## Licence

MIT.
