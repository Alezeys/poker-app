import os
from pathlib import Path
from dotenv import load_dotenv

ENV = Path("config/polymarket.env")
if ENV.exists():
    load_dotenv(ENV)

from py_clob_client_v2 import ClobClient

HOST = "https://clob.polymarket.com"
CHAIN_ID = int(os.getenv("POLYMARKET_CHAIN_ID", "80002"))
PK = os.getenv("POLYMARKET_PRIVATE_KEY")

if not PK:
    print("config/polymarket.env mancante o POLYMARKET_PRIVATE_KEY vuota")
    raise SystemExit(1)

print(f"Chain ID: {CHAIN_ID} (80002=Amoy testnet, 137=Polygon mainnet)")
print(f"Private key length: {len(PK)}")

client = ClobClient(host=HOST, chain_id=CHAIN_ID, key=PK)
try:
    creds = client.create_or_derive_api_key()
    print("L1 OK — API credentials derivate:")
    print("  api_key:", creds.api_key[:8] + "...")
    print("  api_secret:", creds.api_secret[:8] + "...")
    print("  api_passphrase:", creds.api_passphrase[:8] + "...")
except Exception as e:
    print("L1 FALLITA:", repr(e))
    raise SystemExit(1)

try:
    ok = client.get_ok()
    print("CLOB reachable:", ok)
except Exception as e:
    print("CLOB non raggiungibile:", repr(e))
