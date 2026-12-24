"""증권 앱 UI 계약: 손익 색, 주문 확인, 계좌 환경 표시, 표·차트·호가."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QTableWidget, QWidget

from app.features.ui_build.order_ticket import (
    UIBuildOrderTicketMixin,
    order_confirm_text,
    preset_quantity,
)
from app.support.components.market_view import CandleChart, OrderBookLadder
from app.support.components.tables import scale_table, set_cell, setup_table
from app.support.session_mode import is_mock_session
from app.support.theme import TOKENS, build_stylesheet


def _app():
    return QApplication.instance() or QApplication([])


def _checkbox(checked):
    return SimpleNamespace(isChecked=lambda: checked)


class TestSessionMode(unittest.TestCase):
    def test_connected_auth_wins_over_checkbox(self):
        """실계좌로 연결한 뒤 체크박스만 켜도 실거래 보호가 풀리면 안 된다."""
        live = SimpleNamespace(
            auth=SimpleNamespace(mode="live"), chk_mock=_checkbox(True)
        )
        mock = SimpleNamespace(
            auth=SimpleNamespace(mode="mock"), chk_mock=_checkbox(False)
        )
        self.assertFalse(is_mock_session(live))
        self.assertTrue(is_mock_session(mock))

    def test_checkbox_used_before_connection(self):
        self.assertTrue(
            is_mock_session(SimpleNamespace(auth=None, chk_mock=_checkbox(True)))
        )


class TestMarketColors(unittest.TestCase):
    def test_up_is_red_and_down_is_blue_in_both_themes(self):
        for theme in ("dark", "light"):
            up, down = TOKENS[theme]["up"], TOKENS[theme]["down"]
            self.assertGreater(int(up[1:3], 16), int(up[5:7], 16), theme)
            self.assertGreater(int(down[5:7], 16), int(down[1:3], 16), theme)

    def test_themes_style_the_same_selectors(self):
        def selectors(theme):
            qss = build_stylesheet(theme, 1.0)
            return [line for line in qss.splitlines() if line.rstrip().endswith("{")]

        self.assertEqual(selectors("dark"), selectors("light"))


class TestOrderTicketRules(unittest.TestCase):
    def test_preset_quantity(self):
        self.assertEqual(preset_quantity(50, "매수", 70_000, 1_000_000, 0), 7)
        self.assertEqual(preset_quantity(50, "매수", 0, 1_000_000, 0), 0)
        self.assertEqual(preset_quantity(100, "매도", 0, 0, 33), 33)
        self.assertEqual(preset_quantity(10, "매도", 0, 0, 3), 1)
        self.assertEqual(preset_quantity(100, "매도", 0, 0, 0), 0)

    def test_confirm_text_lists_everything_to_check(self):
        text = order_confirm_text(
            {
                "code": "005930",
                "type": "매수",
                "qty": 10,
                "price_type": "지정가",
                "price": 70_000,
            },
            "삼성전자",
            "실거래 계좌, 실주문",
            70_000,
        )
        for part in ("실거래", "삼성전자", "005930", "매수", "10주", "700,000원"):
            self.assertIn(part, text)

    def test_confirm_defaults_to_cancel(self):
        _app()
        seen = {}

        class Host(UIBuildOrderTicketMixin, QWidget):
            def _ticket_position(self, code):
                return {}

            def _session_environment_text(self):
                return "실거래 계좌, 실주문"

        def fake_exec(box):
            default = box.defaultButton()
            seen["default"] = default.text()
            default.click()

        with patch.object(QMessageBox, "exec", fake_exec):
            sent = Host()._confirm_order({"code": "005930", "type": "매수", "qty": 1})
        self.assertEqual(seen["default"], "취소")
        self.assertFalse(sent)


class TestTables(unittest.TestCase):
    def test_alignment_empty_state_and_scale(self):
        _app()
        table = setup_table(
            QTableWidget(),
            ["이름", "가격"],
            numeric=(1,),
            widths=(100, 80),
            empty="없음",
        )
        label = next(
            child
            for child in table.findChildren(QLabel)
            if child.property("empty_state")
        )
        self.assertFalse(label.isHidden())
        table.setRowCount(1)
        self.assertTrue(label.isHidden())
        item = set_cell(table, 0, 1, "1,000", color="#ff0000")
        self.assertTrue(item.textAlignment() & Qt.AlignmentFlag.AlignRight)
        # 색을 지정하지 않으면 이전 손익 색이 남지 않는다
        set_cell(table, 0, 1, "0")
        self.assertIsNone(item.data(Qt.ItemDataRole.ForegroundRole))
        scale_table(table, 1.5)
        self.assertEqual(table.columnWidth(0), 150)


class TestMarketView(unittest.TestCase):
    def test_chart_puts_newest_candle_last(self):
        _app()
        candles = [
            SimpleNamespace(
                date=f"202612{day:02d}",
                open_price=100,
                high_price=130,
                low_price=90,
                close_price=close,
                volume=5,
            )
            for day, close in ((24, 121), (23, 110))
        ]
        chart = CandleChart()
        chart.set_candles(candles)
        self.assertIn("종 121", chart.readout(1))
        self.assertIn("+10.00%", chart.readout(1))

    def test_ladder_keeps_best_quotes_around_the_middle(self):
        _app()
        ladder = OrderBookLadder()
        ladder.set_book(
            SimpleNamespace(
                ask_prices=[101 + i for i in range(10)],
                ask_volumes=[1] * 10,
                bid_prices=[100 - i for i in range(10)],
                bid_volumes=[1] * 10,
            )
        )
        prices = []
        for row in (0, 9, 10, 19):
            item = ladder.item(row, 1)
            assert item is not None
            prices.append(item.text())
        self.assertEqual(prices, ["110", "101", "100", "91"])


if __name__ == "__main__":
    unittest.main()
