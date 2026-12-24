"""Order-ticket dock: symbol context, side toggle, sizing, final confirm.

The ticket only collects and confirms an order. Validation, live guard and
transmission stay in ManualOrdersMixin (single choke point).
"""

import time

from PySide6.QtCore import QRegularExpression, Qt
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDockWidget,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.mixins._typing import TraderMixinBase
from app.support.components.helpers import mark_secondary, set_dynamic_property
from app.support.design_tokens import (
    CONTROL_HEIGHT_LG,
    FORM_ROW_GAP,
    SPACE_MD,
    SPACE_XS,
    SPACE_XXS,
)
from app.support.session_mode import is_mock_session
from app.support.ui_text import display_status
from app.support.widgets import NoScrollSpinBox
from app.support.worker import Worker

TICKET_MIN_WIDTH = 264
TICKET_QUOTE_POLL_SEC = 5
TICKET_QUOTE_STALE_SEC = 15
QTY_PRESETS = (10, 25, 50, 100)


def preset_quantity(percent: int, side: str, price: int, cash: int, held: int) -> int:
    """Shares for a percentage preset: cash-based to buy, holdings-based to sell."""
    if side == "매도":
        if held <= 0:
            return 0
        return held if percent >= 100 else max(1, held * percent // 100)
    if price <= 0:
        return 0
    return max(0, cash * percent // 100 // price)


def order_confirm_text(
    order: dict, name: str, environment: str, estimated_price: int
) -> str:
    """Everything the user must check before an order leaves the app."""
    code = str(order.get("code", ""))
    qty = int(order.get("qty", 0) or 0)
    if order.get("price_type") == "지정가":
        price_line = f"지정가 {int(order.get('price', 0) or 0):,}원"
    else:
        price_line = "시장가 (체결가는 달라질 수 있음)"
    lines = [
        f"환경: {environment}",
        f"종목: {name} ({code})" if name and name != code else f"종목: {code}",
        f"구분: {order.get('type', '')}",
        f"수량: {qty:,}주",
        f"가격: {price_line}",
    ]
    if estimated_price > 0:
        lines.append(f"예상금액: {qty * estimated_price:,}원 (수수료·세금 제외)")
    return "\n".join(lines)


class UIBuildOrderTicketMixin(TraderMixinBase):
    """Right-hand order ticket shared by every workspace."""

    def _create_order_dock(self):
        dock = QDockWidget("주문 티켓", self)
        dock.setObjectName("order_ticket_dock")
        dock.setAllowedAreas(
            Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea
        )
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(TICKET_MIN_WIDTH)
        scroll.setWidget(self._create_order_ticket())
        dock.setWidget(scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self.order_ticket_dock = dock
        return dock

    def _fit_order_ticket_width(self):
        """큰 글꼴에서 주문 버튼이 가려지지 않도록 내용 폭만큼 확보한다."""
        scroll = self.order_ticket_dock.widget()
        if not isinstance(scroll, QScrollArea):
            return
        content = scroll.widget()
        if content is None:
            return
        content.ensurePolished()
        width = max(TICKET_MIN_WIDTH, content.minimumSizeHint().width())
        scroll.setMinimumWidth(width)

    def _create_order_ticket(self):
        box = QWidget()
        box.setObjectName("orderTicket")
        box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(box)
        layout.setContentsMargins(SPACE_MD, SPACE_MD, SPACE_MD, SPACE_MD)
        layout.setSpacing(FORM_ROW_GAP)

        # 매수/매도 토글: 콤보보다 현재 방향이 먼저 보인다
        side_row = QHBoxLayout()
        side_row.setSpacing(SPACE_XS)
        self.ticket_side_group = QButtonGroup(box)
        self.btn_ticket_buy = QPushButton("매수")
        self.btn_ticket_sell = QPushButton("매도")
        for button, side in (
            (self.btn_ticket_buy, "buy"),
            (self.btn_ticket_sell, "sell"),
        ):
            button.setCheckable(True)
            button.setProperty("side_toggle", side)
            button.setAccessibleName(f"{button.text()} 선택")
            self.ticket_side_group.addButton(button)
            side_row.addWidget(button)
        self.btn_ticket_buy.setChecked(True)
        self.ticket_side_group.buttonToggled.connect(
            lambda *_args: self._refresh_order_ticket()
        )
        layout.addLayout(side_row)

        form = QFormLayout()
        form.setHorizontalSpacing(SPACE_XS)
        form.setVerticalSpacing(SPACE_XS)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        self.ticket_code = QLineEdit()
        self.ticket_code.setPlaceholderText("6자리, 예: 005930")
        self.ticket_code.setMaxLength(6)
        self.ticket_code.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"\d{0,6}"), box)
        )
        self.ticket_code.textChanged.connect(self._on_ticket_code_changed)
        form.addRow("종목코드", self.ticket_code)

        self.ticket_name = QLabel("-")
        self.ticket_name.setProperty("value", True)
        self.ticket_name.setWordWrap(True)
        form.addRow("종목명", self.ticket_name)
        self.ticket_quote = QLabel("-")
        self.ticket_quote.setProperty("value", True)
        form.addRow("현재가", self.ticket_quote)
        self.ticket_available = QLabel("-")
        form.addRow("주문가능", self.ticket_available)

        self.ticket_price_type = QComboBox()
        self.ticket_price_type.addItems(["시장가", "지정가"])
        self.ticket_price_type.currentIndexChanged.connect(
            self._on_ticket_price_type_changed
        )
        form.addRow("가격구분", self.ticket_price_type)

        self.ticket_price = NoScrollSpinBox()
        self.ticket_price.setRange(0, 10000000)
        self.ticket_price.setGroupSeparatorShown(True)
        self.ticket_price.setSuffix(" 원")
        self.ticket_price.setMinimumWidth(120)
        self.ticket_price.setSpecialValueText("시장가")
        self.ticket_price.setEnabled(False)
        self.ticket_price.valueChanged.connect(
            lambda _value: self._refresh_order_ticket()
        )
        form.addRow("주문가격", self.ticket_price)

        self.ticket_qty = NoScrollSpinBox()
        self.ticket_qty.setRange(1, 100000)
        self.ticket_qty.setGroupSeparatorShown(True)
        self.ticket_qty.setSuffix(" 주")
        self.ticket_qty.setMinimumWidth(120)
        self.ticket_qty.valueChanged.connect(
            lambda _value: self._refresh_order_ticket()
        )
        form.addRow("주문수량", self.ticket_qty)
        layout.addLayout(form)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(SPACE_XXS)
        self.ticket_presets = []
        for percent in QTY_PRESETS:
            button = QPushButton(f"{percent}%")
            button.setProperty("compact", True)
            button.setAccessibleName(f"주문가능의 {percent}% 수량")
            button.clicked.connect(
                lambda _checked=False, p=percent: self._apply_ticket_preset(p)
            )
            self.ticket_presets.append(button)
            preset_row.addWidget(button)
        layout.addLayout(preset_row)

        total_row = QHBoxLayout()
        total_label = QLabel("예상금액")
        mark_secondary(total_label)
        total_row.addWidget(total_label)
        self.ticket_total = QLabel("-")
        self.ticket_total.setProperty("metric", True)
        self.ticket_total.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        total_row.addWidget(self.ticket_total, 1)
        layout.addLayout(total_row)

        self.btn_ticket_submit = QPushButton("매수 주문")
        self.btn_ticket_submit.setObjectName("orderBtn")
        self.btn_ticket_submit.setProperty("side", "buy")
        self.btn_ticket_submit.setMinimumHeight(CONTROL_HEIGHT_LG)
        self.btn_ticket_submit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ticket_submit.clicked.connect(self._submit_order_ticket)
        layout.addWidget(self.btn_ticket_submit)

        self.ticket_hint = QLabel("")
        self.ticket_hint.setWordWrap(True)
        self.ticket_hint.setProperty("hint", True)
        layout.addWidget(self.ticket_hint)
        layout.addStretch()
        self._refresh_order_ticket()
        return box

    def _toggle_order_ticket(self):
        dock = getattr(self, "order_ticket_dock", None)
        if dock is not None:
            dock.setVisible(not dock.isVisible())

    # -- 상태 ---------------------------------------------------------

    def _ticket_side_text(self) -> str:
        return "매도" if self.btn_ticket_sell.isChecked() else "매수"

    def _ticket_position(self, code: str) -> dict:
        """감시 종목 또는 외부 보유 종목 정보 (없으면 빈 dict)."""
        for attr in ("universe", "external_positions"):
            source = getattr(self, attr, None)
            info = source.get(code) if isinstance(source, dict) else None
            if isinstance(info, dict):
                return info
        return {}

    def _ticket_context(self) -> dict:
        code = self.ticket_code.text().strip()
        info = self._ticket_position(code)
        cached = getattr(self, "_stock_quote_cache", {}).get(code, {})
        prices = [info.get("current", 0), cached.get("price", 0)]
        if not self._ticket_is_streaming(code) and cached.get("at"):
            prices.reverse()  # 실시간 체결이 없으면 방금 조회한 값이 더 정확하다
        current = int(prices[0] or prices[1] or 0)
        limit = self.ticket_price_type.currentIndex() == 1
        return {
            "code": code,
            "tracked": bool(info),
            "name": str(info.get("name", "") or cached.get("name", "") or ""),
            "status": str(info.get("status", "") or ""),
            "current": current,
            "price": int(self.ticket_price.value()) if limit else current,
            "cash": int(
                getattr(self, "virtual_deposit", getattr(self, "deposit", 0)) or 0
            ),
            "held": int(info.get("available_qty", info.get("held", 0)) or 0),
        }

    # -- 현재가 ---------------------------------------------------------

    def _ticket_is_streaming(self, code) -> bool:
        """자동매매 중인 감시 종목은 실시간 체결로 이미 갱신된다."""
        return bool(getattr(self, "is_running", False)) and code in getattr(
            self, "universe", {}
        )

    def _tick_ticket_quote(self):
        """1초 타이머: 실시간 대상이 아닌 티켓 종목의 현재가를 주기적으로 조회한다.

        실시간 구독을 새로 열면 매매용 체결 콜백과 구독 목록을 건드리게 되므로
        REST 조회를 쓴다.
        """
        if not hasattr(self, "ticket_hint"):
            return
        code = self.ticket_code.text().strip()
        if (
            len(code) != 6
            or not (self.is_connected and self.rest_client)
            or not self.order_ticket_dock.isVisible()
            or self._ticket_is_streaming(code)
            or getattr(self, "_ticket_quote_inflight", False)
        ):
            return
        now = time.monotonic()
        last_code, last_at = getattr(self, "_ticket_quote_request", ("", 0.0))
        if code == last_code and now - last_at < TICKET_QUOTE_POLL_SEC:
            return
        self._ticket_quote_request = (code, now)
        self._ticket_quote_inflight = True
        worker = Worker(self.rest_client.get_stock_quote, code)
        worker.signals.result.connect(
            lambda quote, c=code: self._on_ticket_quote(c, quote)
        )
        worker.signals.error.connect(
            lambda _error, c=code: self._on_ticket_quote(c, None)
        )
        self.threadpool.start(worker)

    def _on_ticket_quote(self, code, quote):
        self._ticket_quote_inflight = False
        price = int(getattr(quote, "current_price", 0) or 0)
        if price <= 0:
            return
        previous = self._stock_quote_cache.get(code, {})
        self._stock_quote_cache[code] = {
            "name": str(getattr(quote, "name", "") or previous.get("name", "")),
            "price": price,
            "at": time.monotonic(),
        }
        if code == self.ticket_code.text().strip():
            # 사용자가 입력한 지정가는 덮어쓰지 않고, 비어 있을 때만 채운다
            if (
                self.ticket_price_type.currentIndex() == 1
                and self.ticket_price.value() == 0
                and not self.ticket_price.hasFocus()
            ):
                self.ticket_price.setValue(price)
            self._refresh_order_ticket()

    def _ticket_quote_text(self, code, current) -> str:
        if not current:
            return "-"
        at = self._stock_quote_cache.get(code, {}).get("at")
        fresh = self._ticket_is_streaming(code) or (
            at is not None and time.monotonic() - at <= TICKET_QUOTE_STALE_SEC
        )
        return f"{current:,}원" if fresh else f"{current:,}원 (지연)"

    def _session_environment_text(self) -> str:
        account = "모의투자" if is_mock_session(self) else "실거래"
        signal_only = getattr(self, "_is_signal_only_mode", None)
        if callable(signal_only) and bool(signal_only()):
            return f"{account} 계좌, 신호 전용 (주문 전송 안 함)"
        return f"{account} 계좌, 실주문"

    def _refresh_order_ticket(self):
        """현재 입력과 시세로 티켓의 파생 표시를 갱신한다."""
        if not hasattr(self, "ticket_hint"):
            return
        ctx = self._ticket_context()
        side = self._ticket_side_text()
        buying = side == "매수"
        name = ctx["name"]
        if name and ctx["status"]:
            name = f"{name} ({display_status(ctx['status'])})"
        self.ticket_name.setText(name or "-")
        self.ticket_quote.setText(self._ticket_quote_text(ctx["code"], ctx["current"]))
        self.ticket_available.setText(
            f"{ctx['cash']:,}원" if buying else f"{ctx['held']:,}주"
        )
        qty = int(self.ticket_qty.value())
        total = qty * ctx["price"]
        self.ticket_total.setText(f"{total:,}원" if total else "-")
        self.btn_ticket_submit.setText(f"{side} 주문")
        set_dynamic_property(
            self.btn_ticket_submit, "side", "buy" if buying else "sell"
        )

        ready = bool(ctx["cash"] and ctx["price"]) if buying else ctx["held"] > 0
        for button in self.ticket_presets:
            button.setEnabled(ready)

        tone = ""
        if len(ctx["code"]) != 6:
            hint = "종목코드를 입력하거나 표에서 종목을 선택하세요."
        elif not ctx["tracked"]:
            hint, tone = "감시 종목이나 보유 종목만 주문할 수 있습니다.", "warning"
        elif buying and ctx["code"] not in getattr(self, "universe", {}):
            hint, tone = (
                "감시 목록 밖 보유 종목은 매도만 할 수 있습니다.",
                "warning",
            )
        elif buying and total > ctx["cash"]:
            hint, tone = "예상금액이 주문가능금액을 넘습니다.", "warning"
        elif not buying and qty > ctx["held"]:
            hint, tone = "주문수량이 매도가능수량을 넘습니다.", "warning"
        else:
            hint = self._session_environment_text()
        self.ticket_hint.setText(hint)
        set_dynamic_property(self.ticket_hint, "tone", tone)

    def _on_ticket_code_changed(self, _text):
        # 이전 종목의 지정가가 다음 종목 주문에 남으면 위험하다
        self.ticket_price.setValue(0)
        if self.ticket_price_type.currentIndex() == 1:
            self.ticket_price.setValue(self._ticket_context()["current"])
        self._refresh_order_ticket()

    def _on_ticket_price_type_changed(self, idx):
        limit = idx == 1
        self.ticket_price.setEnabled(limit)
        self.ticket_price.setSpecialValueText("가격 입력" if limit else "시장가")
        self.ticket_price.setValue(self._ticket_context()["current"] if limit else 0)
        self._refresh_order_ticket()

    def _apply_ticket_preset(self, percent):
        ctx = self._ticket_context()
        qty = preset_quantity(
            percent, self._ticket_side_text(), ctx["price"], ctx["cash"], ctx["held"]
        )
        if qty <= 0:
            self._notice_or_log("warning", "선택한 비율로는 1주도 주문할 수 없습니다.")
            return
        self.ticket_qty.setValue(qty)

    def _fill_ticket_price(self, price):
        """호가 더블클릭 → 지정가 입력 (종목이 다르면 종목도 맞춘다)."""
        code = str(getattr(self, "_hoga_loaded_code", "") or "")
        if code and code != self.ticket_code.text().strip():
            self.ticket_code.setText(code)
        self.ticket_price_type.setCurrentIndex(1)
        self.ticket_price.setValue(int(price))
        dock = getattr(self, "order_ticket_dock", None)
        if dock is not None:
            dock.show()

    # -- 전송 ---------------------------------------------------------

    def _confirm_order(self, order, estimated_price=0) -> bool:
        """주문 전송 직전 확인. 기본 버튼은 취소."""
        code = str(order.get("code", ""))
        name = str(self._ticket_position(code).get("name", "") or "")
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("주문 확인")
        box.setText(f"{order.get('type', '')} 주문을 보낼까요?")
        box.setInformativeText(
            order_confirm_text(
                order, name, self._session_environment_text(), int(estimated_price or 0)
            )
        )
        send = box.addButton(
            f"{order.get('type', '')} 주문", QMessageBox.ButtonRole.AcceptRole
        )
        cancel = box.addButton("취소", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() is send

    def _submit_order_ticket(self):
        """티켓 주문을 수동 주문과 동일한 choke point로 실행한다."""
        if not getattr(self, "is_connected", False):
            self._notice_or_log("warning", "주문하려면 먼저 API에 연결하세요.")
            return
        if not getattr(self, "current_account", ""):
            self._notice_or_log("warning", "주문할 계좌를 먼저 선택하세요.")
            return
        limit = self.ticket_price_type.currentIndex() == 1
        order = {
            "code": self.ticket_code.text().strip(),
            "type": self._ticket_side_text(),
            "qty": int(self.ticket_qty.value()),
            "price_type": self.ticket_price_type.currentText(),
            "price": int(self.ticket_price.value()) if limit else 0,
        }
        # 단일 검증 choke point (수동 주문 다이얼로그와 동일)
        if not self._validate_manual_order_request(order):
            return
        estimated = int(order.get("expected_price", 0) or 0)
        if estimated <= 0:
            estimated = self._ticket_context()["price"]
        if not self._confirm_order(order, estimated):
            return
        order["validated"] = True
        self.log(f"주문 티켓 요청: {order['type']} {order['code']} {order['qty']}주")
        dispatcher = getattr(self, "_dispatch_manual_order", None)
        if callable(dispatcher):
            dispatcher(order)
