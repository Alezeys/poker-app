import os, time, json, signal, sys
from pathlib import Path
from datetime import datetime, timezone
from src.monitoring.logging_setup import configure
from src.monitoring.notifier import Notifier
from src.connectors.polymarket import PolymarketConnector
from src.engine.detector import detect_complement_arb
from src.risk.risk_manager import RiskManager, RiskLimits
from src.execution.shadow import ShadowExecutor

STOP_FILE = Path("STOP")
OPPS_FILE = Path("logs/opportunities.jsonl")
OPPS_FILE.parent.mkdir(exist_ok=True)

SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", "60"))
MARKET_LIMIT  = int(os.getenv("MARKET_LIMIT",  "100"))
MIN_EDGE_PCT  = float(os.getenv("MIN_EDGE_PCT", "0.5"))
LOG_LEVEL     = os.getenv("LOG_LEVEL", "INFO")

log = configure(LOG_LEVEL)
notifier = Notifier()
risk = RiskManager(RiskLimits(), log=log)
shadow = ShadowExecutor(risk, notifier=notifier, log=log)
_stop = False

def _on_sig(signum, frame):
    global _stop
    _stop = True
    log.info("shutdown_signal", signal=signum)
    notifier.send(f"🔴 arb-bot: ricevuto segnale {signum}, arresto in corso")

signal.signal(signal.SIGTERM, _on_sig)
signal.signal(signal.SIGINT, _on_sig)

def scan_once():
    c = PolymarketConnector()
    try:
        markets = c.get_markets(limit=MARKET_LIMIT)
    except Exception as e:
        log.error("gamma_fetch_failed", error=str(e))
        notifier.send(f"⚠️ arb-bot: fetch Gamma fallito: {e}")
        return
    log.info("markets_fetched", count=len(markets))
    found = executed = 0
    for m in markets:
        try:
            q = c.quote_from_market(m)
        except Exception as e:
            log.warning("book_fetch_failed", market_id=m.get("id"), error=str(e))
            continue
        o = detect_complement_arb(q, min_edge_pct=MIN_EDGE_PCT)
        if o:
            found += 1
            with OPPS_FILE.open("a") as f:
                f.write(json.dumps(o.to_dict()) + "\n")
            log.info("opportunity", **o.to_dict())
            if shadow.execute(o):
                executed += 1
    log.info("scan_complete", opportunities=found, shadow_executed=executed,
             timestamp=datetime.now(timezone.utc).isoformat())

def main():
    log.info("bot_start", interval=SCAN_INTERVAL, limit=MARKET_LIMIT,
             min_edge_pct=MIN_EDGE_PCT, shadow_mode=True,
             telegram_enabled=notifier.enabled)
    notifier.send(
        f"🟢 arb-bot avviato\nshadow mode attivo\ninterval: {SCAN_INTERVAL}s\n"
        f"min edge: {MIN_EDGE_PCT}%"
    )
    while not _stop:
        if STOP_FILE.exists():
            log.info("kill_switch_triggered")
            notifier.send("🛑 arb-bot: kill switch attivato (file STOP)")
            break
        scan_once()
        for _ in range(SCAN_INTERVAL):
            if _stop or STOP_FILE.exists(): break
            time.sleep(1)
    log.info("bot_stopped")
    notifier.send("⚫ arb-bot fermato")

if __name__ == "__main__":
    sys.exit(main())
