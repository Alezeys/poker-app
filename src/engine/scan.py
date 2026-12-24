import json
from src.connectors.polymarket import PolymarketConnector
from src.engine.detector import detect_complement_arb

def scan(limit: int = 50) -> list:
    c = PolymarketConnector()
    markets = c.get_markets(limit=limit)
    opps = []
    for m in markets:
        try:
            q = c.quote_from_market(m)
        except Exception:
            continue
        o = detect_complement_arb(q)
        if o:
            opps.append(o)
    return opps

if __name__ == "__main__":
    opps = scan(limit=50)
    print(f"Opportunità trovate: {len(opps)}")
    for o in opps[:10]:
        print(json.dumps(o.to_dict(), indent=2))
