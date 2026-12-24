"""5-workspace trade IA for KiwoomProTrader (P1).

13개의 최상위 탭을 5개 워크스페이스로 묶는 구성 레이어다. 기존 탭 빌더
(_create_strategy_tab, _create_chart_tab 등)는 그대로 재사용하므로 조회
로직(Worker 비동기)과 위젯 속성 이름은 그대로 유지된다. 매매 로직 변경 없음.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.mixins._typing import TraderMixinBase
from app.support.components.fluent_nav import (
    NAV_ACTION_ORDER_TICKET,
    NAV_ACTION_THEME,
    FluentNavRail,
)
from app.support.components.helpers import scroll_page
from app.support.design_tokens import SPACE_SM, SPACE_XS

# 최상위 워크스페이스 라벨 (표시 순서 고정, 규칙 §19: emoji 아이콘 금지)
WORKSPACE_TRADE = "매매"
WORKSPACE_EXPLORE = "종목 탐색"
WORKSPACE_PORTFOLIO = "포트폴리오"
WORKSPACE_INTEL = "인텔리전스"
WORKSPACE_SYSTEM = "시스템"

WORKSPACE_LABELS = (
    WORKSPACE_TRADE,
    WORKSPACE_EXPLORE,
    WORKSPACE_PORTFOLIO,
    WORKSPACE_INTEL,
    WORKSPACE_SYSTEM,
)


class UIBuildWorkspacesMixin(TraderMixinBase):
    """5-워크스페이스 페이지 스택 + 좌측 레일."""

    def _create_workspace_tabs(self):
        tabs = QTabWidget()
        self.main_tabs = tabs
        tabs.setObjectName("workspace_tabs")
        try:
            tabs.setDocumentMode(True)
            tabs.setUsesScrollButtons(True)
            tabs.setMovable(False)
        except Exception:
            pass
        tabs.addTab(self._create_trade_workspace(), WORKSPACE_TRADE)
        tabs.addTab(self._create_explore_workspace(), WORKSPACE_EXPLORE)
        tabs.addTab(self._create_portfolio_workspace(), WORKSPACE_PORTFOLIO)
        tabs.addTab(self._create_intel_workspace(), WORKSPACE_INTEL)
        tabs.addTab(self._create_system_workspace(), WORKSPACE_SYSTEM)
        self._hide_workspace_tab_bar(tabs)
        try:
            tabs.currentChanged.connect(self._sync_fluent_nav)
        except Exception:
            pass
        return tabs

    def _hide_workspace_tab_bar(self, tabs) -> None:
        """상단 탭바 숨김 (규칙 §9: QTabWidget 전체-앱 내비게이션 금지).

        QTabWidget은 좌측 레일이 조종하는 페이지 스택으로만 쓰고,
        내비게이션 노출은 FluentNavRail이 담당한다.
        """
        try:
            bar = tabs.tabBar()
            if bar is not None:
                bar.setVisible(False)
        except Exception:
            pass

    def _create_fluent_nav(self):
        """좌측 Fluent 내비게이션 레일 (PySide6 네이티브, 규칙 §9/§27.1)."""
        parent = self if isinstance(self, QWidget) else None
        rail = FluentNavRail(list(WORKSPACE_LABELS), parent)
        try:
            rail.requested.connect(self._goto_workspace)
        except Exception:
            pass
        try:
            rail.action_triggered.connect(self._on_fluent_nav_action)
        except Exception:
            pass
        self.fluent_nav = rail
        return rail

    def _on_fluent_nav_action(self, key) -> None:
        """레일 하단 빠른 동작을 기존 보기 메뉴 동작과 같은 곳으로 연결."""
        if key == NAV_ACTION_ORDER_TICKET:
            toggle = getattr(self, "_toggle_order_ticket", None)
            if callable(toggle):
                toggle()
        elif key == NAV_ACTION_THEME:
            toggle = getattr(self, "_toggle_theme", None)
            if callable(toggle):
                toggle()

    def _sync_fluent_nav(self, index) -> None:
        """탭 변경을 레일 선택에 반영 (레일은 시그널을 역방출하지 않음)."""
        try:
            target = int(index)
        except (TypeError, ValueError):
            return
        rail = getattr(self, "fluent_nav", None)
        sync = getattr(rail, "set_current", None)
        if callable(sync):
            try:
                sync(target)
            except Exception:
                pass

    def _goto_workspace(self, index):
        """워크스페이스 이동. 자동매매 실행 중에도 확인 없이 즉시 이동한다.

        화면 이동은 매매 상태를 바꾸지 않는다. 확인 모달을 띄우면 포지션을
        보러 가는 길을 막고, 정작 중요한 주문 확인까지 습관적으로 넘기게 된다.
        """
        tabs = getattr(self, "main_tabs", None)
        if tabs is not None and 0 <= int(index) < tabs.count():
            tabs.setCurrentIndex(int(index))
            self._sync_fluent_nav(int(index))

    # -- 워크스페이스 -----------------------------------------------

    def _create_trade_workspace(self):
        """매매: 감시 종목과 핵심 진입/청산 수치."""
        return scroll_page(self._create_strategy_tab())

    def _create_explore_workspace(self):
        """종목 탐색: 통합 관심리스트(조건+순위+검색) + 차트 + 호가."""
        sub = QTabWidget()
        sub.addTab(scroll_page(self._create_unified_watchlist()), "순위·조건검색")
        sub.addTab(self._create_chart_tab(), "차트")
        sub.addTab(self._create_orderbook_tab(), "호가")
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sub)
        self.explore_tabs = sub
        return widget

    def _create_unified_watchlist(self):
        """순위와 조건검색을 나란히 놓은 종목 발굴 화면."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, SPACE_XS, 0, 0)

        search_row = QHBoxLayout()
        hint = QLabel(
            "종목을 선택하면 차트·호가·주문 티켓에 함께 입력됩니다. 더블클릭하면 차트를 엽니다."
        )
        hint.setProperty("hint", True)
        search_row.addWidget(hint, 1)
        btn_search = QPushButton("종목검색")
        btn_search.clicked.connect(self._open_stock_search)
        search_row.addWidget(btn_search)
        layout.addLayout(search_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(SPACE_SM)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._create_ranking_tab())
        splitter.addWidget(self._create_condition_tab())
        splitter.setSizes([520, 480])
        layout.addWidget(splitter, 1)
        return widget

    def _create_portfolio_workspace(self):
        """포트폴리오: 통계 + 미체결 주문 + 거래 내역."""
        sub = QTabWidget()
        sub.addTab(scroll_page(self._create_stats_tab()), "통계")
        sub.addTab(self._create_open_orders_tab(), "미체결")
        sub.addTab(self._create_history_tab(), "내역")
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sub)
        return widget

    def _create_intel_workspace(self):
        """인텔리전스: 설정 + 현황 + 리플레이."""
        sub = QTabWidget()
        if hasattr(self, "_create_market_intelligence_settings_tab"):
            sub.addTab(self._create_market_intelligence_settings_tab(), "설정")
        if hasattr(self, "_create_market_intelligence_tab"):
            sub.addTab(scroll_page(self._create_market_intelligence_tab()), "현황")
        if hasattr(self, "_create_market_replay_tab"):
            sub.addTab(scroll_page(self._create_market_replay_tab()), "리플레이")
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sub)
        return widget

    def _create_system_workspace(self):
        """시스템: 상세 설정 + API/알림 + 시스템 진단."""
        sub = QTabWidget()
        sub.addTab(self._create_advanced_tab(), "상세 설정")
        api_tab = self._create_api_tab()
        api_tab.setObjectName("api_tab")
        sub.addTab(api_tab, "API/알림")
        sub.addTab(self._create_diagnostics_tab(), "시스템 진단")
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sub)
        self.system_tabs = sub
        return widget
