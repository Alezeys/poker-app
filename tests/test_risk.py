from src.risk.risk_manager import RiskManager, RiskLimits

def test_position_limit():
    rm = RiskManager(RiskLimits(max_position_usd=100))
    ok, reason = rm.check_pretrade("m1", 150)
    assert not ok and reason == "max_position"
    ok, _ = rm.check_pretrade("m1", 50)
    assert ok

def test_total_exposure_limit():
    rm = RiskManager(RiskLimits(max_position_usd=1000, max_total_exposure_usd=200))
    rm.register_fill("m1", 150)
    ok, reason = rm.check_pretrade("m2", 100)
    assert not ok and reason == "max_total_exposure"

def test_daily_loss_limit():
    rm = RiskManager(RiskLimits(max_daily_loss_usd=50))
    rm.register_fill("m1", 10, pnl_usd=-60)
    ok, reason = rm.check_pretrade("m2", 10)
    assert not ok and reason == "daily_loss_limit"

def test_kill_switch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "STOP").write_text("")
    rm = RiskManager()
    ok, reason = rm.check_pretrade("m1", 10)
    assert not ok and reason == "kill_switch"
