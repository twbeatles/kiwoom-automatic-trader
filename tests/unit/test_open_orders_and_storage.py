"""미체결 취소, 외부 보유 표시, 티켓 현재가, 저장 위치, 단축키 회귀 테스트."""

import importlib.util
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QMessageBox, QTableWidget, QWidget

from api.models import OpenOrder
from api.rest_client import KiwoomRESTClient
from app.features.trading_session.table import TradingSessionTableMixin
from app.features.ui_build.open_orders import UIBuildOpenOrdersMixin
from app.features.ui_build.order_ticket import UIBuildOrderTicketMixin
from app.support.components.tables import setup_table
from config import Config

ROOT = Path(__file__).resolve().parents[2]


def _app():
    return QApplication.instance() or QApplication([])


class _SyncPool:
    def start(self, worker):
        worker.run()


def _order(order_no="1001", remaining=7):
    return OpenOrder(
        order_no=order_no,
        code="005930",
        side="buy",
        quantity=10,
        remaining_qty=remaining,
        price=70_000,
    )


class _OrdersHost(UIBuildOpenOrdersMixin, QWidget):
    def __init__(self, orders, signal_only=False):
        super().__init__()
        self.is_connected = True
        self.is_running = False
        self.current_account = "111"
        self.threadpool = _SyncPool()
        self.rest_client = MagicMock()
        self.rest_client.fetch_open_orders.return_value = orders
        self.rest_client.cancel_order.return_value = SimpleNamespace(success=True)
        self.signal_only = signal_only
        self.notices = []
        self.released = []
        self.synced = []
        self._pending_order_state = {}
        self.page = self._create_open_orders_tab()

    def log(self, _message):
        pass

    def _notice_or_log(self, level, message):
        self.notices.append((level, message))

    def _is_signal_only_mode(self):
        return self.signal_only

    def _stock_label(self, code):
        return code

    def _pending_children(self, _pending):
        return []

    def _manual_pending_map(self):
        return {}

    def _release_stale_pending(self, code, reason):
        self.released.append((code, reason))

    def _sync_position_from_account(self, code):
        self.synced.append(code)


class TestOpenOrders(unittest.TestCase):
    def setUp(self):
        _app()

    def _answer(self, button):
        return patch.object(QMessageBox, "question", return_value=button)

    def test_failed_query_is_not_shown_as_no_orders(self):
        host = _OrdersHost([_order()])
        host._load_open_orders()
        self.assertEqual(host.open_orders_table.rowCount(), 1)
        host.rest_client.fetch_open_orders.return_value = None
        host._load_open_orders()
        self.assertEqual(host.open_orders_table.rowCount(), 1)
        self.assertIn("조회하지 못했습니다", host.lbl_open_orders.text())

    def test_declined_confirmation_sends_nothing(self):
        host = _OrdersHost([_order()])
        host._load_open_orders()
        host.open_orders_table.selectRow(0)
        with self._answer(QMessageBox.StandardButton.No) as question:
            host._cancel_selected_open_order()
        self.assertEqual(question.call_args.args[-1], QMessageBox.StandardButton.No)
        host.rest_client.cancel_order.assert_not_called()

    def test_cancel_sends_remaining_quantity_and_settles_after_requery(self):
        host = _OrdersHost([_order()])
        host._pending_order_state["005930"] = {"order_no": "1001"}
        host._load_open_orders()
        host.open_orders_table.selectRow(0)
        with self._answer(QMessageBox.StandardButton.Yes):
            host._cancel_selected_open_order()
        host.rest_client.cancel_order.assert_called_once_with(
            "111", "1001", "005930", 7
        )
        # 접수만으로는 내부 상태를 풀지 않고, 중복 취소도 막는다
        self.assertEqual(host.released, [])
        self.assertFalse(host.btn_open_order_cancel.isEnabled())
        host.rest_client.fetch_open_orders.return_value = []
        host._load_open_orders()
        self.assertEqual(host.released, [("005930", "USER_CANCEL")])
        self.assertEqual(host.synced, ["005930"])

    def test_account_change_during_confirmation_aborts(self):
        host = _OrdersHost([_order()])
        host._load_open_orders()
        host.open_orders_table.selectRow(0)

        def switch(*_args):
            host.current_account = "222"
            return QMessageBox.StandardButton.Yes

        with patch.object(QMessageBox, "question", side_effect=switch):
            host._cancel_selected_open_order()
        host.rest_client.cancel_order.assert_not_called()

    def test_signal_only_mode_never_sends_cancel(self):
        host = _OrdersHost([_order()], signal_only=True)
        host._load_open_orders()
        host.open_orders_table.selectRow(0)
        self.assertFalse(host.btn_open_order_cancel.isEnabled())
        host._cancel_selected_open_order()
        host.rest_client.cancel_order.assert_not_called()

    def test_selection_follows_order_number_across_refresh(self):
        host = _OrdersHost([_order("1001"), _order("1002")])
        host._load_open_orders()
        host.open_orders_table.selectRow(1)
        host.rest_client.fetch_open_orders.return_value = [_order("1002")]
        host._load_open_orders()
        selected = host._selected_open_order()
        assert selected is not None
        self.assertEqual(selected.order_no, "1002")
        host.rest_client.fetch_open_orders.return_value = [_order("1003")]
        host._load_open_orders()
        self.assertIsNone(host._selected_open_order())

    def test_rest_distinguishes_failure_but_keeps_old_contract(self):
        client = KiwoomRESTClient.__new__(KiwoomRESTClient)
        with patch.object(client, "_request", return_value=None):
            self.assertIsNone(client.fetch_open_orders("111"))
            self.assertEqual(client.get_open_orders("111"), [])


class TestExternalRows(unittest.TestCase):
    def test_external_holdings_follow_universe_rows(self):
        _app()

        class Host(TradingSessionTableMixin):
            def __init__(self):
                self.table = setup_table(
                    QTableWidget(), [str(i) for i in range(10)], numeric=(1,)
                )
                self.current_theme = "dark"
                self.universe = {
                    "005930": {"name": "삼성전자", "current": 1, "status": "watch"}
                }
                self.external_positions = {
                    "035420": {
                        "name": "NAVER",
                        "held": 3,
                        "buy_price": 100,
                        "current": 110,
                        "status": "external_holding",
                    }
                }
                self._dirty_codes = {"005930"}
                self._code_to_row = {}

        host = Host()
        host._refresh_table()

        def text(row, column):
            item = host.table.item(row, column)
            assert item is not None
            return item.text()

        self.assertEqual(host.table.rowCount(), 2)
        self.assertEqual(text(0, 0), "삼성전자")
        self.assertEqual(text(1, 0), "NAVER")
        self.assertEqual(text(1, 6), "+10.00%")
        host.external_positions.clear()
        host._refresh_external_rows()
        self.assertEqual(host.table.rowCount(), 1)


class TestTicketQuote(unittest.TestCase):
    def test_stale_quote_is_labelled(self):
        host = SimpleNamespace(
            is_running=False,
            universe={},
            _stock_quote_cache={"005930": {"at": time.monotonic()}},
        )
        host._ticket_is_streaming = lambda code: (
            UIBuildOrderTicketMixin._ticket_is_streaming(host, code)  # pyright: ignore[reportArgumentType]
        )

        def text():
            return UIBuildOrderTicketMixin._ticket_quote_text(host, "005930", 70_000)  # pyright: ignore[reportArgumentType]

        self.assertEqual(text(), "70,000원")
        host._stock_quote_cache["005930"]["at"] -= 60
        self.assertIn("지연", text())
        host.is_running, host.universe = True, {"005930": {}}
        self.assertEqual(text(), "70,000원")


class TestStorageLocation(unittest.TestCase):
    def _load_config(self):
        spec = importlib.util.spec_from_file_location(
            "_frozen_config_probe", ROOT / "app" / "configuration" / "base.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"_frozen_config_probe": module}):
            spec.loader.exec_module(module)
        return module.Config

    def test_frozen_exe_uses_persistent_user_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch.object(sys, "frozen", True, create=True),
                patch.dict(os.environ, {"LOCALAPPDATA": tmp}),
            ):
                config = self._load_config()
            base = Path(tmp) / "KiwoomTrader"
            self.assertTrue(base.is_dir())
            for value in (
                config.SETTINGS_FILE,
                config.TRADE_HISTORY_FILE,
                config.PRESETS_FILE,
                config.LOG_DIR,
                config.DATA_DIR,
                config.ORDER_LIFECYCLE_EVENTS_FILE,
            ):
                self.assertTrue(Path(value).is_relative_to(base), value)

    def test_source_run_keeps_repository_folder(self):
        self.assertEqual(Path(self._load_config().BASE_DIR), ROOT)


class TestShortcuts(unittest.TestCase):
    def test_save_key_does_not_start_trading(self):
        self.assertEqual(Config.SHORTCUTS["save_settings"], "Ctrl+S")
        self.assertNotEqual(Config.SHORTCUTS["start_trading"], "Ctrl+S")

    def test_no_duplicate_shortcuts(self):
        keys = [QKeySequence(key).toString() for key in Config.SHORTCUTS.values()]
        keys += [f"Alt+{i}" for i in range(1, 6)]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()
