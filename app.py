#!/usr/bin/env python3
"""Long-Tail Scout — Solana long-tail token board with risk flags.

Zero-dependency Python (stdlib only) so judges can run it anywhere:
    python3 app.py            # demo mode with sample data
    COINGECKO_API_KEY=... python3 app.py   # live CoinGecko data

Analytics/education only. Not financial advice.
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from scout import coingecko, mock_data, solana
from scout.scoring import enrich

ROOT = Path(__file__).parent
PORT = int(os.environ.get("PORT", "8000"))


def board_payload() -> dict:
    if coingecko.api_key():
        try:
            tokens = coingecko.fetch_solana_board()
            cards = sorted((enrich(t) for t in tokens),
                           key=lambda c: c["score"]["total"], reverse=True)
            return {"mode": "live", "source": "CoinGecko onchain API (Solana)",
                    "tokens": cards}
        except coingecko.CoinGeckoError as e:
            return {"mode": "error", "source": "CoinGecko onchain API (Solana)",
                    "error": str(e), "tokens": []}
    cards = sorted((enrich(t) for t in mock_data.SAMPLE_TOKENS),
                   key=lambda c: c["score"]["total"], reverse=True)
    return {"mode": "demo",
            "source": "Sample data (set COINGECKO_API_KEY for live CoinGecko data)",
            "tokens": cards}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            self._send(200, (ROOT / "static" / "index.html").read_bytes(),
                       "text/html; charset=utf-8")
        elif url.path == "/api/board":
            self._json(200, board_payload())
        elif url.path == "/api/wallet":
            address = (parse_qs(url.query).get("address") or [""])[0].strip()
            if address.lower() == "demo":
                self._json(200, mock_data.SAMPLE_WALLET)
                return
            try:
                self._json(200, solana.wallet_holdings(address))
            except solana.SolanaError as e:
                self._json(400, {"error": str(e)})
        elif url.path == "/api/health":
            self._json(200, {"ok": True,
                             "mode": "live" if coingecko.api_key() else "demo"})
        else:
            self._json(404, {"error": "not found"})

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}")


if __name__ == "__main__":
    mode = "LIVE (CoinGecko key found)" if coingecko.api_key() else "DEMO (sample data)"
    print(f"Long-Tail Scout on http://localhost:{PORT} — {mode}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
