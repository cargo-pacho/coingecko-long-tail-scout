"""Read-only Solana wallet watch via public JSON-RPC.

No wallet connection, no signing, no seed phrase — the user pastes a
public address and we read its token accounts with
getTokenAccountsByOwner. That is the whole trust model.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
_BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


class SolanaError(Exception):
    pass


def valid_address(address: str) -> bool:
    return bool(_BASE58.match(address or ""))


def wallet_holdings(address: str) -> dict:
    if not valid_address(address):
        raise SolanaError("That does not look like a Solana address "
                          "(32-44 base58 characters).")
    rpc = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    payload = {
        "jsonrpc": "2.0", "id": 1, "method": "getTokenAccountsByOwner",
        "params": [address, {"programId": TOKEN_PROGRAM},
                   {"encoding": "jsonParsed"}],
    }
    req = urllib.request.Request(
        rpc, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise SolanaError(f"Solana RPC request failed: {e}") from e
    if "error" in data:
        raise SolanaError(f"Solana RPC error: {data['error'].get('message', data['error'])}")
    holdings = []
    for acct in data.get("result", {}).get("value", []):
        info = acct.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
        amount = info.get("tokenAmount", {}).get("uiAmount")
        if info.get("mint") and amount:
            holdings.append({"mint": info["mint"], "ui_amount": amount})
    holdings.sort(key=lambda h: h["ui_amount"], reverse=True)
    return {"address": address, "demo": False, "holdings": holdings}
