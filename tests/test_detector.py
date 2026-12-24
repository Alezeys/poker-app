from datetime import datetime, timezone
from src.connectors.polymarket import MarketQuote, OrderBook, PriceLevel
from src.engine.detector import detect_complement_arb

def _q(yes_asks, no_asks):
    return MarketQuote(
        market_id="m1", question="test",
        yes_book=OrderBook(bids=[], asks=[PriceLevel(price=p, size=s) for p, s in yes_asks]),
        no_book =OrderBook(bids=[], asks=[PriceLevel(price=p, size=s) for p, s in no_asks]),
        timestamp=datetime.now(timezone.utc),
    )

def test_no_arb_when_sum_above_one():
    q = _q([(0.60, 100)], [(0.45, 100)])  # 1.05
    assert detect_complement_arb(q) is None

def test_simple_arb():
    q = _q([(0.40, 100)], [(0.55, 100)])  # 0.95 -> 5% edge
    o = detect_complement_arb(q, min_edge_pct=0.5)
    assert o is not None
    assert abs(o.edge_pct - 5.0) < 0.01
    assert o.max_size_usd == 100

def test_edge_below_threshold_rejected():
    q = _q([(0.49, 100)], [(0.50, 100)])  # 0.99 -> 1% edge
    assert detect_complement_arb(q, min_edge_pct=2.0) is None

def test_walks_multiple_levels():
    # primo livello: 0.30+0.50=0.80 (size 50); secondo: 0.50+0.55=1.05 (stop)
    q = _q([(0.30, 50), (0.50, 200)], [(0.50, 50), (0.55, 200)])
    o = detect_complement_arb(q, min_edge_pct=0.5)
    assert o is not None
    assert o.max_size_usd == 50
    assert abs(o.edge_pct - 20.0) < 0.01

def test_asymmetric_depth_uses_min():
    # YES ha 100 al primo livello, NO ne ha 30: possiamo fare solo 30 al prezzo buono
    q = _q([(0.40, 100)], [(0.50, 30), (0.70, 100)])
    o = detect_complement_arb(q, min_edge_pct=0.5)
    assert o is not None
    assert o.max_size_usd == 30
