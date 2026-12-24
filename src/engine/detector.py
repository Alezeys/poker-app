from dataclasses import dataclass, asdict
from typing import Optional
from src.connectors.polymarket import MarketQuote

@dataclass
class Opportunity:
    strategy: str
    venue_a: str
    venue_b: str
    market_id_a: str
    market_id_b: str
    edge_pct: float
    max_size_usd: float
    yes_cost: float
    no_cost: float
    timestamp: str
    legs: list

    def to_dict(self): return asdict(self)

def detect_complement_arb(
    q: MarketQuote,
    min_edge_pct: float = 0.5,
    fee_rate: float = 0.0,
) -> Optional[Opportunity]:
    """
    Complement arb: YES_ask + NO_ask < 1 -> profit certo a scadenza.
    Cammina i due book in parallelo, compra size uguali su entrambi i lati.
    """
    if not q.yes_book.asks or not q.no_book.asks:
        return None

    threshold = 1.0 - (min_edge_pct / 100.0)
    yes_asks = q.yes_book.asks  # già ordinati ascendente per prezzo
    no_asks  = q.no_book.asks

    i = j = 0
    rem_yes = yes_asks[0].size
    rem_no  = no_asks[0].size
    total_size = 0.0
    total_cost = 0.0

    while i < len(yes_asks) and j < len(no_asks):
        py = yes_asks[i].price
        pn = no_asks[j].price
        pair_cost = py + pn
        # costo netto per azione-pair dopo le fee
        if pair_cost * (1.0 + fee_rate) >= threshold:
            break
        take = min(rem_yes, rem_no)
        if take <= 0:
            break
        total_size += take
        total_cost += take * pair_cost
        rem_yes -= take
        rem_no  -= take
        if rem_yes <= 1e-12:
            i += 1
            if i < len(yes_asks): rem_yes = yes_asks[i].size
        if rem_no <= 1e-12:
            j += 1
            if j < len(no_asks): rem_no = no_asks[j].size

    if total_size <= 0:
        return None

    avg_pair_cost = total_cost / total_size
    edge_pct = (1.0 - avg_pair_cost) * 100.0 - (avg_pair_cost * fee_rate * 100.0)
    if edge_pct < min_edge_pct:
        return None

    return Opportunity(
        strategy="complement_arb",
        venue_a=q.venue, venue_b=q.venue,
        market_id_a=q.market_id, market_id_b=q.market_id,
        edge_pct=round(edge_pct, 4),
        max_size_usd=round(total_size, 2),  # 1 share YES + 1 share NO = ~$1 per coppia
        yes_cost=round(yes_asks[0].price, 4),
        no_cost=round(no_asks[0].price, 4),
        timestamp=q.timestamp.isoformat(),
        legs=[
            {"venue": q.venue, "market_id": q.market_id, "side": "YES", "action": "BUY", "size": round(total_size, 2)},
            {"venue": q.venue, "market_id": q.market_id, "side": "NO",  "action": "BUY", "size": round(total_size, 2)},
        ],
    )
