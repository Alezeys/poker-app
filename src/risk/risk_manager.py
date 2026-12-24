from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional
import structlog

STOP_FILE = Path("STOP")

@dataclass
class RiskLimits:
    max_position_usd: float = 100.0
    max_total_exposure_usd: float = 500.0
    max_daily_loss_usd: float = 50.0
    max_slippage_pct: float = 1.0

class RiskManager:
    def __init__(self, limits: Optional[RiskLimits] = None, log=None):
        self.limits = limits or RiskLimits()
        self.log = log or structlog.get_logger()
        self.positions: dict[str, float] = {}
        self.total_exposure = 0.0
        self.daily_pnl = 0.0
        self._day = date.today()

    def _roll_day(self):
        if date.today() != self._day:
            self._day = date.today()
            self.daily_pnl = 0.0

    def kill_switch_active(self) -> bool:
        return STOP_FILE.exists()

    def check_pretrade(self, market_id: str, size_usd: float) -> tuple[bool, str]:
        if self.kill_switch_active():
            return False, "kill_switch"
        self._roll_day()
        if self.daily_pnl <= -self.limits.max_daily_loss_usd:
            return False, "daily_loss_limit"
        if self.positions.get(market_id, 0.0) + size_usd > self.limits.max_position_usd:
            return False, "max_position"
        if self.total_exposure + size_usd > self.limits.max_total_exposure_usd:
            return False, "max_total_exposure"
        return True, "ok"

    def register_fill(self, market_id: str, size_usd: float, pnl_usd: float = 0.0):
        self.positions[market_id] = self.positions.get(market_id, 0.0) + size_usd
        self.total_exposure += size_usd
        self.daily_pnl += pnl_usd
        self.log.info("risk_fill", market_id=market_id, size_usd=size_usd,
                      total_exposure=self.total_exposure, daily_pnl=self.daily_pnl)
