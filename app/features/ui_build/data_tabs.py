"""UI construction mixin for KiwoomProTrader."""

# pyright: reportWildcardImportFromLibrary=false

from PySide6.QtCore import Qt
from PySide6.QtWidgets import *

from app.mixins._typing import TraderMixinBase
from app.support.components.helpers import mark_secondary, set_dynamic_property
from app.support.components.tables import setup_table
from app.support.design_tokens import SPACE_LG


class UIBuildDataTabsMixin(TraderMixinBase):
    def _create_stats_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.stats_labels = {}
        stats_group = QGroupBox("오늘의 성과")
        grid = QGridLayout()

        for i, (key, label) in enumerate(
            [
                ("trades", "총 거래 횟수"),
                ("wins", "이익 거래"),
                ("winrate", "승률"),
                ("profit", "실현 손익"),
                ("max_profit", "최대 수익"),
                ("max_loss", "최대 손실"),
            ]
        ):
            caption = QLabel(label)
            mark_secondary(caption)
            grid.addWidget(caption, i // 3, (i % 3) * 2)
            lbl = QLabel("-")
            lbl.setProperty("value", True)
            self.stats_labels[key] = lbl
            grid.addWidget(lbl, i // 3, (i % 3) * 2 + 1)

        stats_group.setLayout(grid)
        layout.addWidget(stats_group)
        portfolio_group = QGroupBox("포트폴리오 요약")
        portfolio_grid = QGridLayout()
        self.portfolio_labels = {}
        for i, (key, label) in enumerate(
            [
                ("pnl", "손익"),
                ("weight", "상위 비중"),
                ("exposure", "시장별 평가액"),
                ("health", "확인 필요"),
            ]
        ):
            caption = QLabel(label)
            mark_secondary(caption)
            portfolio_grid.addWidget(caption, i, 0)
            value = QLabel("-")
            value.setWordWrap(True)
            self.portfolio_labels[key] = value
            portfolio_grid.addWidget(value, i, 1)
        portfolio_grid.setColumnStretch(1, 1)
        portfolio_grid.setHorizontalSpacing(SPACE_LG)
        portfolio_group.setLayout(portfolio_grid)
        layout.addWidget(portfolio_group)
        self._refresh_portfolio_cards()

        btn_refresh = QPushButton("새로고침")
        btn_refresh.clicked.connect(self._update_stats)
        btn_refresh.clicked.connect(self._refresh_portfolio_cards)
        layout.addWidget(btn_refresh, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()
        return widget

    def _refresh_portfolio_cards(self):
        """통계 탭 포트폴리오 요약 카드 갱신 (보유/외부/내역 기반)."""
        labels = getattr(self, "portfolio_labels", None)
        if not labels:
            return
        try:
            from app.support.portfolio_summary import compute_portfolio_summary
        except Exception:
            return
        import datetime as _datetime

        today = _datetime.datetime.now().strftime("%Y-%m-%d")
        universe = getattr(self, "universe", {})
        if not isinstance(universe, dict):
            universe = {}
        external = getattr(self, "external_positions", {})
        if not isinstance(external, dict):
            external = {}
        history = getattr(self, "trade_history", [])
        if not isinstance(history, list):
            history = []
        summary = compute_portfolio_summary(universe, external, history, today=today)
        labels["pnl"].setText(
            f"합계 {summary['total_pnl']:+,.0f}원"
            f" (실현 {summary['realized_pnl']:+,.0f}원, 평가 {summary['unrealized_pnl']:+,.0f}원)"
        )
        total = summary["total_pnl"]
        set_dynamic_property(
            labels["pnl"],
            "profit_state",
            "up" if total > 0 else ("down" if total < 0 else "flat"),
        )

        def stock_name(code):
            info = universe.get(code) or external.get(code) or {}
            return str(info.get("name", "") or code)

        top = ", ".join(
            f"{stock_name(code)} {w * 100:.1f}%"
            for code, w in summary["top_weights"]
            if w > 0
        )
        labels["weight"].setText(
            f"{top} (평가 합계 {summary['eval_total']:,.0f}원)" if top else "-"
        )
        market_top = sorted(
            summary["exposures"]["market"].items(), key=lambda kv: -kv[1]
        )[:2]
        labels["exposure"].setText(
            ", ".join(
                f"{name} {amount:,.0f}원" for name, amount in market_top if amount
            )
            or "-"
        )
        counts = summary["counts"]
        failed = counts["sync_failed"]
        labels["health"].setText(
            f"동기화 실패 {failed}종목, 외부 보유 {counts['external']}종목"
        )
        set_dynamic_property(labels["health"], "tone", "warning" if failed else "")

    def _create_history_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.history_table = setup_table(
            QTableWidget(),
            ["시간", "종목", "구분", "가격", "수량", "금액", "손익", "사유"],
            numeric=(3, 4, 5, 6),
            empty="오늘 체결된 거래가 없습니다.",
        )
        layout.addWidget(self.history_table)

        btn_layout = QHBoxLayout()
        btn_export = QPushButton("CSV 내보내기")
        btn_export.clicked.connect(self._export_csv)
        btn_layout.addWidget(btn_export)
        btn_clear = QPushButton("오늘 기록 삭제")
        btn_clear.clicked.connect(self._clear_today_history)
        btn_layout.addWidget(btn_clear)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self._refresh_history_table()
        return widget

    def _create_diagnostics_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        action_row = QHBoxLayout()
        self.btn_diag_resync_selected = QPushButton("선택 종목 재동기화")
        self.btn_diag_resync_selected.clicked.connect(
            self._on_diagnostic_resync_selected
        )
        action_row.addWidget(self.btn_diag_resync_selected)
        self.btn_diag_release_sync_failed = QPushButton("동기화 실패 해제 요청")
        self.btn_diag_release_sync_failed.clicked.connect(
            self._on_diagnostic_release_sync_failed_selected
        )
        action_row.addWidget(self.btn_diag_release_sync_failed)
        action_row.addStretch()
        layout.addLayout(action_row)

        cols = [
            "코드",
            "종목명",
            "대기 주문 방향",
            "대기 주문 사유",
            "대기 만료 시각",
            "동기화 상태",
            "재시도 횟수",
            "마지막 동기화 오류",
            "최근 갱신",
            "외부 데이터 상태",
            "외부 데이터 시각",
            "외부 데이터 경과(초)",
            "시장 상태",
            "보호 사유",
            "인텔리전스 소스 상태",
            "자동매매 정책",
            "수량 배수",
            "청산 정책",
            "마지막 이벤트 ID",
            "시장 위험 모드",
            "주문 안정성 모드",
            "대기 주문 상태",
            "미체결 수량",
            "동기화 실패 사유",
        ]
        self.diagnostic_table = setup_table(
            QTableWidget(),
            cols,
            numeric=(6, 11, 16, 22),
            widths=[72, 110] + [120] * (len(cols) - 2),
            empty="진단할 종목이 없습니다. 자동매매를 시작하면 종목별 상태가 표시됩니다.",
        )
        self.diagnostic_table.itemSelectionChanged.connect(
            self._on_diagnostic_selection_changed
        )
        layout.addWidget(self.diagnostic_table)

        self.diag_detail_panel = QPlainTextEdit()
        self.diag_detail_panel.setReadOnly(True)
        self.diag_detail_panel.setMaximumHeight(120)
        self.diag_detail_panel.setPlainText("선택된 종목이 없습니다.")
        layout.addWidget(self.diag_detail_panel)

        info = QLabel(
            "주문/동기화 상태를 실시간으로 진단합니다. 이 화면은 읽기 전용입니다."
        )
        info.setWordWrap(True)
        layout.addWidget(info)
        return widget

    def _create_api_tab(self):
        """API/알림 설정 탭"""
        tab_widget = QWidget()
        tab_layout = QVBoxLayout(tab_widget)
        tab_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)

        # API 인증
        group1 = QGroupBox("키움 REST API 인증")
        form1 = QFormLayout()
        self.input_app_key = QLineEdit()
        self.input_app_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_app_key.setPlaceholderText("키움 App Key")
        form1.addRow("앱 키:", self.input_app_key)
        self.input_secret = QLineEdit()
        self.input_secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_secret.setPlaceholderText("키움 Secret Key")
        form1.addRow("시크릿 키:", self.input_secret)
        self.chk_mock = QCheckBox("모의투자 사용")
        self.chk_mock.setToolTip(
            "앱 키를 발급받은 환경과 같아야 합니다. 바꾸면 다음 연결부터 적용됩니다."
        )
        self.chk_mock.toggled.connect(lambda _on: self._refresh_session_state())
        form1.addRow("", self.chk_mock)
        group1.setLayout(form1)
        layout.addWidget(group1)

        # 텔레그램
        group2 = QGroupBox("텔레그램 알림")
        form2 = QFormLayout()
        self.input_tg_token = QLineEdit()
        self.input_tg_token.setPlaceholderText("텔레그램 Bot Token")
        form2.addRow("봇 토큰:", self.input_tg_token)
        self.input_tg_chat = QLineEdit()
        self.input_tg_chat.setPlaceholderText("텔레그램 Chat ID")
        form2.addRow("챗 ID:", self.input_tg_chat)
        self.chk_use_telegram = QCheckBox("텔레그램 알림 사용")
        form2.addRow("", self.chk_use_telegram)
        group2.setLayout(form2)
        layout.addWidget(group2)

        info = QLabel(
            "뉴스·공시 등 인텔리전스 설정은 [인텔리전스 > 설정], "
            "자동 실행과 화면 설정은 [시스템 > 상세 설정 > 시스템]에 있습니다."
        )
        info.setWordWrap(True)
        mark_secondary(info)
        layout.addWidget(info)

        btn_save = QPushButton("전체 설정 저장")
        btn_save.clicked.connect(self._save_settings)
        layout.addWidget(btn_save, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()

        scroll.setWidget(content_widget)
        tab_layout.addWidget(scroll)

        return tab_widget
