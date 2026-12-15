import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest
import xlrd

script = Path(__file__).resolve().parents[1] / "scripts/11_prospective_trial.py"
spec = importlib.util.spec_from_file_location("trial", script)
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)


def test_previous_day_and_state_peak_column(monkeypatch):
    rows = [["Report for previous day", "Date of Reporting:", "13-Dec-2026"],
            ["C. Power Supply Position in States"], ["", "Energy Met", "Max. Demand"],
            ["States", "(MU)", "Met during the day (MW)"], ["Rajasthan", 100, 9876]]
    class Sheet:
        nrows = len(rows)
        row_values = staticmethod(rows.__getitem__)
    class Book:
        def sheet_by_name(self, name):
            assert name == "MOP_E"
            return Sheet()
    monkeypatch.setattr(xlrd, "open_workbook", lambda **kw: Book())
    assert trial.parse_report(b"", date(2026, 12, 12)) == 9876
    with pytest.raises(ValueError):
        trial.parse_report(b"", date(2026, 12, 13))


def test_late_receipt_cannot_enter_issue(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "TRIAL", tmp_path)
    now = trial.cutoff(date(2026, 12, 14))
    folder = tmp_path / "receipts"
    folder.mkdir()
    (folder / "late.json").write_text(json.dumps(dict(date="2026-12-12",
        received_utc=(now + trial.DELTA).isoformat(), peak_met_raw_mw=12345)))
    assert trial.known_reports(now) == {}
    assert trial.snapshot(date(2026, 12, 14), 12345, {}, [])["intervals_mw"] == dict.fromkeys(["80", "90", "95"])

def test_signed_error_window_and_immutable_first_report():
    day = trial.START + 40*trial.DELTA
    now = trial.cutoff(day)
    known, records = {}, []
    for i in range(31):
        prior = day - (i+1)*trial.DELTA
        records.append((prior, {"persistence_mw": 15000}))
        known[prior] = [(now, {"peak_met_raw_mw": 20000}),
                        (now-trial.DELTA, {"peak_met_raw_mw": 15000 + i*(-1)**i})]
    warm = trial.snapshot(day, 15000, known, records[:-1])
    assert warm["past_error_count"] == 29
    assert not any(warm["intervals_mw"].values())
    assert all(x is None for x in warm["risk_shares"].values())
    ready = trial.snapshot(day, 15000, known, records)
    assert ready["past_error_count"] == 30
    assert ready["intervals_mw"]["80"] == [14975, 15025]
    assert ready["intervals_mw"]["90"] == [14972, 15028]
    assert ready["risk_shares"] == dict(protocol=1, fixed=1, capacity=.5, seasonal=None)


def test_receipt_scoring_and_revisions(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "TRIAL", tmp_path)
    day = trial.START
    stamp = trial.cutoff(day) - trial.timedelta(minutes=1)
    path = tmp_path / f"{day}.json"
    issue = dict(target=str(day), issued_utc=stamp.isoformat(), persistence_mw=15000,
                 load=dict(received_utc=stamp.isoformat(), date=str(day-2*trial.DELTA)),
                 past_error_count=30, intervals_mw={"80":[14990,15010], "90":[14980,15020]},
                 risk_limits_mw={"capacity":15000}, risk_shares={"capacity":.8})
    trial.save(path, issue)
    original = path.read_bytes()
    class Clock(trial.datetime):
        @classmethod
        def now(cls, tz):
            return stamp + 4*trial.DELTA
    monkeypatch.setattr(trial, "datetime", Clock)
    trial.refresh()
    summary = tmp_path / "uncertainty_summary.txt"
    assert "90% | 1 | 0 | 0 | pending" in summary.read_text()
    for i, peak in enumerate([15020, 14900]):
        trial.save(tmp_path / "receipts" / f"{i}.json",
                   dict(date=str(day), peak_met_raw_mw=peak,
                        received_utc=(stamp+(2+i)*trial.DELTA).isoformat()))
    trial.refresh()
    trial.refresh()
    assert "80% | 1 | 1 | 0 | 0.00% | 20.0 | 0 | 1" in summary.read_text()
    assert "90% | 1 | 1 | 1 | 100.00% | 40.0" in summary.read_text()
    assert "capacity | 1 | 1 | 80.00% | 100.00% | -20.00" in summary.read_text()
    assert path.read_bytes() == original
    assert trial.pd.read_csv(tmp_path / "uncertainty_daily.csv").revisions.tolist() == [1]
    assert "capacity,80-100%,1,1" in (tmp_path / "risk_calibration.csv").read_text()
    issue["issued_utc"] = trial.cutoff(day).isoformat()
    path.write_text(json.dumps(issue))
    with pytest.raises(ValueError, match="timing"):
        trial.refresh()


def test_seasonal_history_gate():
    from trial_risk import seasonal_limit
    day = trial.START
    dates = trial.pd.date_range("2023-12-13", "2026-12-12")
    known = {d.date(): [(trial.cutoff(day), {"peak_met_raw_mw": 14000})] for d in dates}
    assert seasonal_limit(day, known) == 14000
    del known[dates[-1].date()]
    assert seasonal_limit(day, known) is None
