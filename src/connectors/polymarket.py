import json
from datetime import datetime, timezone
import httpx
from pydantic import BaseModel

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"

class PriceLevel(BaseModel):
    price: float
    size: float

class OrderBook(BaseModel):
    bids: list[PriceLevel]
    asks: list[PriceLevel]

class MarketQuote(BaseModel):
    venue: str = "polymarket"
    market_id: str
    question: str
    yes_book: OrderBook
    no_book: OrderBook
    timestamp: datetime

def _to_book(raw: dict) -> OrderBook:
    return OrderBook(
        bids=[PriceLevel(price=float(l["price"]), size=float(l["size"])) for l in raw.get("bids", [])],
        asks=[PriceLevel(price=float(l["price"]), size=float(l["size"])) for l in raw.get("asks", [])],
    )

class PolymarketConnector:
    def __init__(self, timeout: float = 10.0):
        self.client = httpx.Client(timeout=timeout, headers={"User-Agent": "arb-bot/0.1"})

    def get_markets(self, limit: int = 20) -> list[dict]:
        r = self.client.get(f"{GAMMA}/markets",
                            params={"closed": "false", "active": "true", "limit": limit})
        r.raise_for_status()
        return r.json()

    def get_book(self, token_id: str) -> dict:
        r = self.client.get(f"{CLOB}/book", params={"token_id": token_id})
        r.raise_for_status()
        return r.json()

    def quote_from_market(self, m: dict) -> MarketQuote:
        raw_ids = m.get("clobTokenIds") or "[]"
        token_ids = json.loads(raw_ids) if isinstance(raw_ids, str) else raw_ids
        if len(token_ids) < 2:
            raise ValueError("clobTokenIds mancanti o non validi")
        yes_id, no_id = token_ids[0], token_ids[1]
        return MarketQuote(
            market_id=m.get("id", ""),
            question=m.get("question", ""),
            yes_book=_to_book(self.get_book(yes_id)),
            no_book=_to_book(self.get_book(no_id)),
            timestamp=datetime.now(timezone.utc),
        )

if __name__ == "__main__":
    c = PolymarketConnector()
    m = c.get_markets(limit=1)[0]
    q = c.quote_from_market(m)
    print("Mercato:", q.question)
    print("YES bids:", len(q.yes_book.bids), "asks:", len(q.yes_book.asks))
    print("NO  bids:", len(q.no_book.bids),  "asks:", len(q.no_book.asks))
    if q.yes_book.asks:
        print("Miglior YES ask:", q.yes_book.asks[0].price, "size", q.yes_book.asks[0].size)
    if q.no_book.asks:
        print("Miglior NO ask:",  q.no_book.asks[0].price,  "size", q.no_book.asks[0].size)
