import json
from pathlib import Path
from fastapi import FastAPI

OPPS   = Path("logs/opportunities.jsonl")
TRADES = Path("logs/shadow_trades.jsonl")
STOP   = Path("STOP")

app = FastAPI(title="arb-bot dashboard", version="0.1")

def _tail(path: Path, n: int) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        lines = f.readlines()[-n:]
    return [json.loads(l) for l in lines if l.strip()]

def _count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open() as f:
        return sum(1 for _ in f)

@app.get("/")
def root():
    return {"name": "arb-bot", "endpoints": ["/status", "/opportunities?limit=50", "/trades?limit=50"]}

@app.get("/status")
def status():
    return {
        "opportunities_count": _count(OPPS),
        "trades_count": _count(TRADES),
        "kill_switch_active": STOP.exists(),
    }

@app.get("/opportunities")
def opportunities(limit: int = 50):
    return _tail(OPPS, limit)

@app.get("/trades")
def trades(limit: int = 50):
    return _tail(TRADES, limit)
