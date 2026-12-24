"""미체결 주문 목록과 개별 취소 화면."""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from app.mixins._typing import TraderMixinBase
from app.support.components.helpers import mark_secondary, set_dynamic_property
from app.support.components.tables import set_cell, setup_table
from app.support.theme import table_status_color
from app.support.worker import Worker

OPEN_ORDER_POLL_SEC = 10
SIDE_LABELS = {"buy": "매수", "sell": "매도"}


class UIBuildOpenOrdersMixin(TraderMixinBase):
    """브로커 미체결 주문을 보여주고 한 건씩 취소한다."""

    _open_orders: list
    _open_orders_account: str
    _open_orders_inflight: bool
    _open_orders_countdown: int
    _open_orders_after_cancel: set
    _open_orders_cancelling: set

    def _create_open_orders_tab(self):
        self._open_orders = []
        self._open_orders_account = ""
        self._open_orders_inflight = False
        self._open_orders_countdown = 0
        self._open_orders_after_cancel = set()
        self._open_orders_cancelling = set()

        widget = QWidget()
        layout = QVBoxLayout(widget)
        row = QHBoxLayout()
        self.btn_open_orders_refresh = QPushButton("새로고침")
        self.btn_open_orders_refresh.clicked.connect(self._load_open_orders)
        row.addWidget(self.btn_open_orders_refresh)
        self.lbl_open_orders = QLabel("API에 연결하면 미체결 주문을 조회합니다.")
        mark_secondary(self.lbl_open_orders)
        row.addWidget(self.lbl_open_orders, 1)
        self.btn_open_order_cancel = QPushButton("선택 주문 취소")
        self.btn_open_order_cancel.setEnabled(False)
        self.btn_open_order_cancel.clicked.connect(self._cancel_selected_open_order)
        row.addWidget(self.btn_open_order_cancel)
        layout.addLayout(row)

        self.open_orders_table = setup_table(
            QTableWidget(),
            ["종목", "구분", "주문가", "주문수량", "미체결", "상태", "주문번호"],
            numeric=(2, 3, 4),
            widths=(180, 64, 90, 84, 84, 90, 110),
            empty="표시할 미체결 주문이 없습니다.",
        )
        self.open_orders_table.setAccessibleName("미체결 주문")
        self.open_orders_table.itemSelectionChanged.connect(
            self._sync_open_order_actions
        )
        layout.addWidget(self.open_orders_table, 1)
        return widget

    # -- 조회 -----------------------------------------------------------

    def _tick_open_orders(self):
        """1초 타이머: 화면이 보일 때만 주기적으로 다시 조회한다."""
        if not hasattr(self, "open_orders_table"):
            return
        account = str(getattr(self, "current_account", "") or "")
        connected = bool(self.is_connected and self.rest_client and account)
        if self._open_orders_account and (
            not connected or account != self._open_orders_account
        ):
            # 다른 계좌의 주문을 현재 계좌 주문처럼 보이게 두지 않는다
            self._open_orders_account = ""
            self._render_open_orders([])
            self._set_open_orders_status("API에 연결하면 미체결 주문을 조회합니다.")
        if not connected or not self.open_orders_table.isVisible():
            self._open_orders_countdown = 0
            return
        self._sync_open_order_actions()
        self._open_orders_countdown -= 1
        if self._open_orders_countdown <= 0:
            self._load_open_orders()

    def _load_open_orders(self, *_args):
        account = str(getattr(self, "current_account", "") or "")
        if not (self.is_connected and self.rest_client and account):
            self._notice_or_log("warning", "미체결 주문을 보려면 API에 연결하세요.")
            return
        if self._open_orders_inflight:
            return
        self._open_orders_inflight = True
        self._open_orders_countdown = OPEN_ORDER_POLL_SEC
        worker = Worker(self.rest_client.fetch_open_orders, account)
        worker.signals.result.connect(
            lambda orders, a=account: self._on_open_orders(a, orders)
        )
        worker.signals.error.connect(
            lambda _error, a=account: self._on_open_orders(a, None)
        )
        self.threadpool.start(worker)

    def _on_open_orders(self, account, orders):
        self._open_orders_inflight = False
        if account != str(getattr(self, "current_account", "") or ""):
            return
        if orders is None:
            # 실패를 '미체결 없음'으로 보여주면 남은 주문을 놓친다
            self._set_open_orders_status(
                "미체결 주문을 조회하지 못했습니다. 목록이 최신이 아닐 수 있습니다.",
                "warning",
            )
            return
        rows = [order for order in orders if int(order.remaining_qty or 0) > 0]
        # 접수된 뒤에도 남아 있는 주문은 다시 취소할 수 있게 한다
        self._open_orders_cancelling -= {no for _, no in self._open_orders_after_cancel}
        self._open_orders_account = account
        self._render_open_orders(rows)
        self._set_open_orders_status(f"미체결 {len(rows)}건")
        self._settle_cancelled_orders({order.order_no for order in rows})

    def _set_open_orders_status(self, text, tone=""):
        self.lbl_open_orders.setText(text)
        set_dynamic_property(self.lbl_open_orders, "tone", tone)

    def _render_open_orders(self, orders):
        selected = self._selected_open_order()
        self._open_orders = list(orders)
        table = self.open_orders_table
        table.blockSignals(True)
        table.clearSelection()
        table.setCurrentCell(-1, -1)
        table.setRowCount(len(self._open_orders))
        theme = str(getattr(self, "current_theme", "dark") or "dark")
        for row, order in enumerate(self._open_orders):
            role = {"buy": "profit_up", "sell": "profit_down"}.get(order.side)
            values = (
                self._stock_label(order.code),
                SIDE_LABELS.get(order.side, "확인 필요"),
                f"{order.price:,}" if order.price else "시장가",
                f"{order.quantity:,}",
                f"{order.remaining_qty:,}",
                order.status or "-",
                order.order_no,
            )
            for column, text in enumerate(values):
                color = table_status_color(theme, role) if role else None
                set_cell(table, row, column, text, color=color if column == 1 else None)
        table.blockSignals(False)
        # 자동 갱신으로 순서가 바뀌어도 같은 주문번호를 계속 선택한다
        if selected is not None:
            for row, order in enumerate(self._open_orders):
                if order.order_no == selected.order_no:
                    table.selectRow(row)
                    break
        self._sync_open_order_actions()

    def _selected_open_order(self):
        table = self.open_orders_table
        row = table.currentRow()
        if not table.selectedItems() or not 0 <= row < len(self._open_orders):
            return None
        return self._open_orders[row]

    def _sync_open_order_actions(self):
        signal_only = bool(self._is_signal_only_mode())
        order = self._selected_open_order()
        self.btn_open_order_cancel.setEnabled(
            order is not None
            and not signal_only
            and order.order_no not in self._open_orders_cancelling
        )
        self.btn_open_order_cancel.setToolTip(
            "신호 전용 모드에서는 취소 요청도 전송하지 않습니다."
            if signal_only
            else "선택한 주문의 남은 수량을 취소합니다."
        )

    # -- 취소 -----------------------------------------------------------

    def _cancel_selected_open_order(self):
        order = self._selected_open_order()
        account = self._open_orders_account
        if order is None or account != self.current_account:
            return
        if not (self.is_connected and self.rest_client):
            self._notice_or_log("warning", "주문을 취소하려면 API에 연결하세요.")
            return
        if self._is_signal_only_mode():
            self._notice_or_log(
                "warning", "신호 전용 모드에서는 취소 요청을 전송하지 않습니다."
            )
            return
        side = SIDE_LABELS.get(order.side, "")
        answer = QMessageBox.question(
            self,
            "주문 취소 확인",
            f"종목: {self._stock_label(order.code)}\n구분: {side or '확인 필요'}\n"
            f"미체결: {order.remaining_qty:,}주\n주문번호: {order.order_no}\n\n"
            "남은 수량을 취소할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        # 확인창이 떠 있는 동안 연결이나 계좌가 바뀌었을 수 있다
        if answer != QMessageBox.StandardButton.Yes:
            return
        if not self.rest_client or account != self.current_account:
            self._notice_or_log(
                "warning", "계좌 또는 연결이 바뀌어 취소하지 않았습니다."
            )
            return
        self._open_orders_cancelling.add(order.order_no)
        self._sync_open_order_actions()
        self.log(f"미체결 취소 요청: {order.code} 주문번호 {order.order_no}")
        worker = Worker(
            self.rest_client.cancel_order,
            account,
            order.order_no,
            order.code,
            order.remaining_qty,
        )
        worker.signals.result.connect(
            lambda result, o=order: self._on_open_order_cancelled(o, result)
        )
        worker.signals.error.connect(
            lambda error, o=order: self._on_open_order_cancel_failed(o, error)
        )
        self.threadpool.start(worker)

    def _on_open_order_cancelled(self, order, result):
        if not bool(getattr(result, "success", False)):
            self._on_open_order_cancel_failed(order, getattr(result, "message", ""))
            return
        self._open_orders_after_cancel.add((order.code, order.order_no))
        self._notice_or_log(
            "success", f"취소 요청이 접수됐습니다: {self._stock_label(order.code)}"
        )
        # 접수와 확정은 다르다. 목록에서 사라졌는지 바로 다시 확인한다.
        self._open_orders_countdown = 1

    def _on_open_order_cancel_failed(self, order, error):
        self._open_orders_cancelling.discard(order.order_no)
        self._notice_or_log(
            "error", f"주문 취소 실패: {self._stock_label(order.code)} {error}"
        )
        self._open_orders_countdown = 1
        self._sync_open_order_actions()

    def _settle_cancelled_orders(self, open_order_nos):
        """취소가 확정된 주문의 내부 대기 상태를 정리한다.

        매매 중에는 실시간 주문 이벤트가 같은 일을 하므로 건드리지 않는다.
        매매를 멈춘 뒤에는 그 이벤트가 없어 예약 현금이 묶인 채로 남는다.
        """
        for code, order_no in list(self._open_orders_after_cancel):
            if order_no in open_order_nos:
                continue
            self._open_orders_after_cancel.discard((code, order_no))
            if self.is_running:
                continue
            pending = self._pending_order_state.get(code)
            if (
                isinstance(pending, dict)
                and not self._pending_children(pending)
                and str(pending.get("order_no", "") or "") == order_no
            ):
                self._release_stale_pending(code, "USER_CANCEL")
            manual = self._manual_pending_map().get(code)
            if (
                isinstance(manual, dict)
                and str(manual.get("order_no", "") or "") == order_no
            ):
                self._clear_manual_pending_order(code)
            self._sync_position_from_account(code)
