import json, uuid
from datetime import datetime, timezone
from pathlib import Path
import structlog
from src.engine.detector import Opportunity
from src.risk.risk_manager import RiskManager
from src.monitoring.notifier import Notifier

TRADES_FILE = Path("logs/shadow_trades.jsonl")
TRADES_FILE.parent.mkdir(exist_ok=True)

class ShadowExecutor:
    def __init__(self, risk: RiskManager, notifier: Notifier | None = None, log=None):
        self.risk = risk
        self.notifier = notifier or Notifier()
        self.log = log or structlog.get_logger()

    def execute(self, opp: Opportunity) -> bool:
        size = opp.max_size_usd
        if size <= 0:
            return False
        ok, reason = self.risk.check_pretrade(opp.market_id_a, size)
        if not ok:
            self.log.warning("shadow_rejected", reason=reason,
                             market_id=opp.market_id_a, size=size)
            return False

        avg_cost = opp.yes_cost + opp.no_cost
        theoretical_pnl = (1.0 - avg_cost) * size

        fill = {
            "trade_id": str(uuid.uuid4()),
            "mode": "shadow",
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "strategy": opp.strategy,
            "market_id": opp.market_id_a,
            "venue": opp.venue_a,
            "size_usd": round(size, 2),
            "avg_pair_cost": round(avg_cost, 4),
            "edge_pct": opp.edge_pct,
            "theoretical_pnl_usd": round(theoretical_pnl, 4),
            "legs": opp.legs,
        }
        with TRADES_FILE.open("a") as f:
            f.write(json.dumps(fill) + "\n")

        self.risk.register_fill(opp.market_id_a, size, pnl_usd=0.0)
        self.log.info("shadow_fill", **{k: fill[k] for k in
                      ("trade_id","market_id","size_usd","theoretical_pnl_usd")})

        self.notifier.send(
            f"🟡 <b>SHADOW FILL</b>\n"
            f"market: {opp.market_id_a}\n"
            f"size: ${size:.2f}\n"
            f"edge: {opp.edge_pct:.2f}%\n"
            f"P&L teorico: ${theoretical_pnl:.2f}"
        )
        return True
