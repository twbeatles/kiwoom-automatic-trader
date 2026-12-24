import datetime
import unittest
from pathlib import Path
from unittest.mock import patch

from app.main_window import KiwoomProTrader


class _DummyItem:
    def __init__(self, text=""):
        self._text = str(text)
        self.foreground = None

    def text(self):
        return self._text

    def setText(self, text):
        self._text = str(text)

    def setData(self, *_args):
        return None

    def setTextAlignment(self, *_args, **_kwargs):
        return None

    def setForeground(self, color):
        self.foreground = color


class _DummyTable:
    def property(self, _name):
        return None

    def __init__(self):
        self._rows = 0
        self._items = {}

    def rowCount(self):
        return self._rows

    def setRowCount(self, rows):
        self._rows = int(rows)

    def setUpdatesEnabled(self, _enabled):
        return None

    def item(self, row, col):
        return self._items.get((row, col))

    def setItem(self, row, col, item):
        self._items[(row, col)] = item


class _Harness:
    _diag_fmt_dt = staticmethod(KiwoomProTrader._diag_fmt_dt)
    _diag_age_seconds = staticmethod(KiwoomProTrader._diag_age_seconds)
    _refresh_diagnostics = KiwoomProTrader._refresh_diagnostics

    def __init__(self):
        now = datetime.datetime.now() - datetime.timedelta(seconds=12)
        self.universe = {
            "005930": {
                "name": "삼성전자",
                "status": "watch",
                "external_status": "fresh",
                "external_updated_at": now,
                "external_error": "",
                "market_state": "normal",
                "last_guard_reason": "shock_guard",
            }
        }
        self._diagnostics_by_code = {"005930": {"last_update": datetime.datetime.now()}}
        self._pending_order_state = {}
        self._diagnostics_dirty_codes = {"005930"}
        self._guard_reason_by_code = {}
        self._global_risk_mode = "shock"
        self._order_health_mode = "normal"
        self.diagnostic_table = _DummyTable()


class TestDiagnosticsExternalColumns(unittest.TestCase):
    def test_diagnostics_schema_contains_external_columns(self):
        cols = [
            "외부 데이터 상태",
            "외부 데이터 시각",
            "외부 데이터 경과(초)",
            "시장 상태",
            "보호 사유",
            "시장 위험 모드",
            "주문 안정성 모드",
        ]
        source = "\n".join(
            file.read_text(encoding="utf-8")
            for file in Path("app/features/ui_build").glob("*.py")
        )
        for col in cols:
            self.assertIn(col, source)

    def test_refresh_diagnostics_populates_external_values(self):
        trader = _Harness()
        with patch("app.support.components.tables.QTableWidgetItem", _DummyItem):
            trader._refresh_diagnostics()

        status_item = trader.diagnostic_table.item(0, 9)
        updated_item = trader.diagnostic_table.item(0, 10)
        age_item = trader.diagnostic_table.item(0, 11)
        market_state_item = trader.diagnostic_table.item(0, 12)
        guard_reason_item = trader.diagnostic_table.item(0, 13)
        intel_source_item = trader.diagnostic_table.item(0, 14)
        risk_mode_item = trader.diagnostic_table.item(0, 19)
        self.assertIsNotNone(status_item)
        self.assertIsNotNone(updated_item)
        self.assertIsNotNone(age_item)
        self.assertIsNotNone(market_state_item)
        self.assertIsNotNone(guard_reason_item)
        self.assertIsNotNone(intel_source_item)
        self.assertIsNotNone(risk_mode_item)
        assert status_item is not None
        assert updated_item is not None
        assert age_item is not None
        assert market_state_item is not None
        assert guard_reason_item is not None
        assert intel_source_item is not None
        assert risk_mode_item is not None
        status = status_item.text()
        updated = updated_item.text()
        age = age_item.text()
        market_state = market_state_item.text()
        guard_reason = guard_reason_item.text()
        intel_source = intel_source_item.text()
        risk_mode = risk_mode_item.text()

        self.assertEqual(status, "최신")
        self.assertTrue(updated)
        self.assertTrue(age.isdigit())
        self.assertEqual(market_state, "정상")
        self.assertEqual(guard_reason, "시장 쇼크 보호")
        self.assertEqual(intel_source, "")
        self.assertEqual(risk_mode, "시장 충격")


if __name__ == "__main__":
    unittest.main()
