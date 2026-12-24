"""UI construction mixin for KiwoomProTrader."""

# pyright: reportWildcardImportFromLibrary=false

from PySide6.QtCore import Qt
from PySide6.QtWidgets import *

from app.mixins._typing import TraderMixinBase
from app.support import ui_icons_rc  # noqa: F401  (Qt 리소스 등록)
from app.support.components.helpers import mark_secondary, set_dynamic_property
from app.support.components.infobar import InfoBarHost
from app.support.components.tables import setup_table
from app.support.design_tokens import SPACE_MD, SPACE_SM, SPACE_XS
from app.support.session_mode import is_mock_session
from app.support.theme import apply_accessibility_names, apply_theme
from app.support.ui_scale import recommended_density
from app.support.widgets import NoScrollComboBox

POSITION_COLUMNS = (
    "종목명",
    "현재가",
    "목표가",
    "상태",
    "보유",
    "매입가",
    "수익률",
    "평가손익",
    "최고수익",
    "투자금",
)


class _DashboardCard(QFrame):
    """좁아지면 보조 버튼을 접어 금액이 잘리지 않게 하는 상단 카드."""

    def __init__(self):
        super().__init__()
        self.setObjectName("dashboardCard")
        # (행 레이아웃, 접을 수 있는 버튼, 버튼을 보여도 되는지)
        self.collapsible = []

    def fit(self):
        for row, buttons, allowed in self.collapsible:
            used = row.sizeHint().width()
            gap = row.spacing()
            for button in buttons:
                if button.isHidden():
                    used += button.sizeHint().width() + gap
            margins = self.contentsMargins()
            room = self.width() - 2 * SPACE_SM - margins.left() - margins.right()
            for button in buttons:
                button.setVisible(used <= room or allowed())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()


class UIBuildLayoutMixin(TraderMixinBase):
    def _init_ui(self):
        self.setWindowTitle(
            "키움 자동매매 도우미 v4.5 | Kiwoom Pro Algo-Trader [REST API]"
        )
        self._apply_hidpi_defaults()
        self._apply_display_aware_geometry()
        startup_theme = getattr(self, "_apply_startup_theme", None)
        if callable(startup_theme):
            startup_theme()
        else:
            apply_theme(self)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(SPACE_XS)
        layout.setContentsMargins(SPACE_SM, SPACE_XS, SPACE_SM, SPACE_XS)

        # 계좌/안전 상태 (상단 고정)
        layout.addWidget(self._create_dashboard())

        # 비차단 알림(InfoBar) 호스트: 성공/경고/오류는 모달 대신 여기로 (§15)
        self.infobar = InfoBarHost()
        layout.addWidget(self.infobar)

        # 위: 작업 화면 / 아래: 보유·감시 종목 + 로그 (항상 보임)
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        main_splitter.setHandleWidth(SPACE_XS)
        main_splitter.setChildrenCollapsible(False)
        main_splitter.addWidget(self._create_tabs())
        main_splitter.addWidget(self._create_stock_panel())
        main_splitter.setStretchFactor(0, 3)
        main_splitter.setStretchFactor(1, 2)
        main_splitter.setSizes([440, 280])
        layout.addWidget(main_splitter, 1)

        self._create_statusbar()
        apply_accessibility_names(self)
        self._refresh_session_state()
        installer = getattr(self, "_install_system_theme_watcher", None)
        if callable(installer):
            installer()

    def _screen_scale_hints(self):
        """Return (device_pixel_ratio, logical_dpi) of the current screen."""
        try:
            screen = self.screen()
        except Exception:
            return None, None
        if screen is None:
            return None, None
        ratio = None
        try:
            ratio = float(screen.devicePixelRatio())
        except Exception:
            ratio = None
        dpi = None
        try:
            dpi = float(screen.logicalDotsPerInchX())
        except Exception:
            try:
                dpi = float(screen.logicalDotsPerInch())
            except Exception:
                dpi = None
        return ratio, dpi

    def _apply_hidpi_defaults(self):
        """Pick first-run density on high-ratio displays.

        Font scale is intentionally NOT lifted: theme fonts are emitted
        in pt so the OS scale already applies, and an app multiplier on
        top renders HiDPI text too large. Saved settings (applied later
        by _load_settings) always win; this only sets the starting
        density so HiDPI first runs stay usable.
        """
        ratio, dpi = self._screen_scale_hints()
        if str(getattr(self, "ui_density", "compact")) == "compact":
            if recommended_density(ratio, dpi) == "comfortable":
                self.ui_density = "comfortable"

    def _apply_display_aware_geometry(self):
        """Size the window from the available screen, not fixed pixels."""
        base_w, base_h, min_w, min_h = 1400, 950, 1100, 700
        try:
            screen = self.screen()
            avail = screen.availableGeometry() if screen is not None else None
        except Exception:
            avail = None
        if avail is None:
            self.setGeometry(100, 100, base_w, base_h)
            self.setMinimumSize(min_w, min_h)
            return
        try:
            avail_w = int(avail.width())
            avail_h = int(avail.height())
        except Exception:
            self.setGeometry(100, 100, base_w, base_h)
            self.setMinimumSize(min_w, min_h)
            return
        width = max(900, min(base_w, int(avail_w * 0.92)))
        height = max(650, min(base_h, int(avail_h * 0.90)))
        self.resize(width, height)
        self.setMinimumSize(min(min_w, width), min(min_h, height))

    def _create_dashboard(self):
        """상단 바: 안전 상태 · 계좌 · 매매 제어 (모든 화면에서 고정).

        1행은 "지금 실제 돈이 움직이는가"와 제어, 2행은 금액이다.
        금액은 항목마다 라벨을 나눠, 좁은 창에서도 숫자가 중간에 잘리지 않는다.
        """
        card = _DashboardCard()
        outer = QVBoxLayout(card)
        outer.setSpacing(SPACE_XS)
        outer.setContentsMargins(SPACE_SM, SPACE_XS, SPACE_SM, SPACE_XS)

        row1 = QHBoxLayout()
        row1.setSpacing(SPACE_XS)
        self.lbl_env_badge = QLabel()
        self.lbl_exec_badge = QLabel()
        self.lbl_status = QLabel("API 연결 안 됨")
        self.lbl_status.setProperty("badge", "disconnected")
        for badge in (self.lbl_env_badge, self.lbl_exec_badge, self.lbl_status):
            row1.addWidget(badge)

        self.combo_acc = NoScrollComboBox()
        self.combo_acc.setMinimumWidth(120)
        self.combo_acc.setPlaceholderText("계좌 선택")
        self.combo_acc.setToolTip("매매에 사용할 계좌")
        self.combo_acc.currentTextChanged.connect(self._on_account_changed)
        row1.addWidget(self.combo_acc)

        self.btn_connect = QPushButton("API 연결")
        self.btn_connect.setObjectName("connectBtn")
        self.btn_connect.setProperty("primary", True)
        self.btn_connect.setToolTip("키움 REST API 연결 (Ctrl+L)")
        self.btn_connect.clicked.connect(self.connect_api)
        row1.addWidget(self.btn_connect)
        row1.addStretch(1)

        self.btn_start = QPushButton("자동매매 시작")
        self.btn_start.setObjectName("startBtn")
        self.btn_start.setToolTip("자동매매 시작 (Ctrl+Shift+R)")
        self.btn_start.clicked.connect(self.start_trading)
        self.btn_start.setEnabled(False)
        row1.addWidget(self.btn_start)

        self.btn_stop = QPushButton("중지")
        self.btn_stop.setToolTip("신규 주문을 멈추고 미체결 주문을 취소합니다 (Ctrl+Q)")
        self.btn_stop.clicked.connect(self.stop_trading)
        self.btn_stop.setEnabled(False)
        row1.addWidget(self.btn_stop)

        # 오클릭 방지: 청산은 시작/중지와 떨어뜨린다
        row1.addSpacing(SPACE_MD)
        self.btn_emergency = QPushButton("긴급 전량청산")
        self.btn_emergency.setObjectName("emergencyBtn")
        self.btn_emergency.setToolTip(
            "보유 종목 전체를 시장가로 매도합니다. 실행 전에 확인합니다 (Ctrl+Shift+X)"
        )
        self.btn_emergency.clicked.connect(self._emergency_liquidate)
        self.btn_emergency.setEnabled(False)
        row1.addWidget(self.btn_emergency)
        outer.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(SPACE_XS)
        self.lbl_deposit = QLabel("-")
        self.lbl_equity = QLabel("-")
        self.lbl_profit = QLabel("-")
        self.lbl_realized = QLabel("-")
        for index, (title, value) in enumerate(
            (
                ("주문가능", self.lbl_deposit),
                ("총자산", self.lbl_equity),
                ("평가손익", self.lbl_profit),
                ("오늘 실현손익", self.lbl_realized),
            )
        ):
            if index:
                row2.addSpacing(SPACE_MD)
            caption = QLabel(title)
            mark_secondary(caption)
            value.setProperty("metric", True)
            value.setAccessibleName(title)
            row2.addWidget(caption)
            row2.addWidget(value)
        row2.addStretch(1)
        btn_preset = QPushButton("프리셋")
        btn_preset.clicked.connect(self._open_presets)
        row2.addWidget(btn_preset)
        btn_search = QPushButton("종목검색")
        btn_search.setToolTip("종목명이나 코드로 검색 (Ctrl+F)")
        btn_search.clicked.connect(self._open_stock_search)
        row2.addWidget(btn_search)
        outer.addLayout(row2)
        # 접힌 버튼은 메뉴(매매 > API 연결, 도구)와 단축키로 계속 쓸 수 있다
        card.collapsible = [
            (row1, (self.btn_connect,), lambda: not self.is_connected),
            (row2, (btn_preset, btn_search), lambda: False),
        ]
        self.dashboard_card = card
        return card

    def _refresh_session_state(self):
        """안전 상태 배지와 제어 버튼을 실제 세션 상태에 맞춘다 (1초 타이머)."""
        if not hasattr(self, "lbl_env_badge"):
            return
        connected = bool(getattr(self, "is_connected", False))
        mock = is_mock_session(self)
        self.lbl_env_badge.setText("모의투자" if mock else "실거래")
        self.lbl_env_badge.setToolTip(
            "현재 연결된 계좌 환경" if connected else "다음 연결에 사용할 계좌 환경"
        )
        # 빨간 배지는 실제 돈이 움직일 수 있는 조합에서만 쓴다
        signal_only = bool(self._is_signal_only_mode())
        self.lbl_exec_badge.setText("신호 전용" if signal_only else "실주문")
        self.lbl_exec_badge.setToolTip(
            "주문을 전송하지 않고 기록만 합니다"
            if signal_only
            else "조건이 맞으면 주문이 전송됩니다"
        )
        real_money = not mock and not signal_only
        set_dynamic_property(
            self.lbl_env_badge,
            "badge",
            "live" if real_money else ("caution" if not mock else "off"),
        )
        set_dynamic_property(
            self.lbl_exec_badge,
            "badge",
            "live" if real_money else ("off" if signal_only else "caution"),
        )
        set_dynamic_property(self.btn_connect, "primary", not connected)

        realized = int(getattr(self, "daily_realized_profit", 0) or 0)
        self.lbl_realized.setText(f"{realized:+,}원" if realized else "0원")
        set_dynamic_property(
            self.lbl_realized,
            "profit_state",
            "up" if realized > 0 else ("down" if realized < 0 else "flat"),
        )
        # 자동매매를 멈춘 뒤에도 보유 종목이 남아 있으면 청산할 수 있어야 한다
        self.btn_emergency.setEnabled(
            connected
            and (
                bool(getattr(self, "is_running", False))
                or bool(self._collect_liquidation_targets())
            )
        )
        self.dashboard_card.fit()
        self._refresh_external_rows()
        self._tick_ticket_quote()
        self._tick_open_orders()
        self._refresh_order_ticket()

    def _create_tabs(self):
        """좌측 Fluent 레일 + 5-워크스페이스 스택 (규칙 §9: 상단 탭바 내비게이션 금지).

        QTabWidget(탭바 숨김)은 페이지 스택으로만 쓰고, 내비게이션 노출은
        좌측 FluentNavRail이 담당한다. 우측 주문 티켓 도크는 그대로 둔다.
        """
        tabs = self._create_workspace_tabs()
        rail = self._create_fluent_nav()
        try:
            rail.set_current(tabs.currentIndex())
        except Exception:
            pass
        container = QWidget()
        box = QHBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        box.addWidget(rail)
        box.addWidget(tabs, 1)
        self.workspace_container = container
        self._create_order_dock()
        return container

    def _create_stock_panel(self):
        """감시·보유 종목 표와 로그를 좌우로 배치한 하단 패널."""
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(SPACE_XS)
        splitter.setChildrenCollapsible(False)
        splitter.setMinimumHeight(180)

        self.table = setup_table(
            QTableWidget(),
            POSITION_COLUMNS,
            numeric=(1, 2, 4, 5, 6, 7, 8, 9),
            widths=(108, 72, 72, 96, 48, 72, 72, 84, 72, 92),
            empty="감시 중인 종목이 없습니다.\n매매 화면에서 종목을 입력하고 자동매매를 시작하세요.",
        )
        self.table.setAlternatingRowColors(True)
        self.table.setAccessibleName("감시·보유 종목")
        self.table.itemSelectionChanged.connect(
            lambda: self._link_selected_stock(self.table)
        )
        splitter.addWidget(self.table)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setAccessibleName("실행 로그")
        splitter.addWidget(self.log_text)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([780, 320])
        return splitter

    def _create_statusbar(self):
        # 시간 표시
        self.status_time = QLabel()
        mark_secondary(self.status_time)

        # 매매 상태 배지
        self.status_trading = QLabel("자동매매 대기중")
        self.status_trading.setProperty("badge", "off")

        status_bar = self.statusBar()
        if status_bar is None:
            return
        status_bar.addWidget(self.status_time)
        status_bar.addWidget(self.status_trading)
        status_bar.addPermanentWidget(QLabel("v4.5 | 키움 REST API"))

    def notify_bar(self, level, title, body="", duration_ms=6000):
        """Non-modal InfoBar notice with log fallback (rules §15)."""
        host = getattr(self, "infobar", None)
        show = getattr(host, "show_message", None)
        if callable(show):
            try:
                # 오류는 읽고 닫을 시간을 더 준다
                if level == "error":
                    duration_ms = max(duration_ms, 15000)
                return show(level, title, body, duration_ms)
            except Exception:
                pass
        log = getattr(self, "log", None)
        if callable(log):
            log(f"[{level}] {title} {body}".strip())
        return None

    def _notice_or_log(self, level, message):
        """사용자 조작에 대한 안내: 화면 알림 + 로그 기록."""
        if getattr(self, "infobar", None) is not None:
            self.notify_bar(level, message)
        self.log(message)
