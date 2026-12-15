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
    assert trial.intervals(date(2026, 12, 14), 12345, {}) == (0, {"80": None, "95": None})
