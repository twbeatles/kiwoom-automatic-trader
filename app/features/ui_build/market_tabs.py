"""UI construction mixin for KiwoomProTrader."""

# pyright: reportWildcardImportFromLibrary=false

from PySide6.QtWidgets import *

from app.mixins._typing import TraderMixinBase
from app.support.components.helpers import make_section_header
from app.support.components.market_view import CandleChart, OrderBookLadder
from app.support.components.tables import setup_table
from app.support.design_tokens import SPACE_XS
from app.support.widgets import NoScrollComboBox


class UIBuildMarketTabsMixin(TraderMixinBase):
    def _stock_code_input(self, on_submit):
        """종목코드 입력칸 (Enter = 조회)."""
        field = QLineEdit("005930")
        field.setMaxLength(6)
        field.setMinimumWidth(88)
        field.setMaximumWidth(140)
        field.setAccessibleName("종목코드")
        field.returnPressed.connect(on_submit)
        return field

    def _create_chart_tab(self):
        """캔들 차트 탭 (표 보기 전환 가능)"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, SPACE_XS, 0, 0)

        ctrl_layout = QHBoxLayout()
        ctrl_layout.addWidget(QLabel("종목코드"))
        self.btn_chart_load = QPushButton("차트 조회")
        self.btn_chart_load.clicked.connect(self._load_chart)
        self.chart_code_input = self._stock_code_input(self.btn_chart_load.click)
        ctrl_layout.addWidget(self.chart_code_input)

        self.chart_type_combo = NoScrollComboBox()
        self.chart_type_combo.addItems(
            ["일봉", "주봉", "1분봉", "5분봉", "15분봉", "30분봉", "60분봉"]
        )
        self.chart_type_combo.setAccessibleName("봉 종류")
        ctrl_layout.addWidget(self.chart_type_combo)
        ctrl_layout.addWidget(self.btn_chart_load)

        self.chart_info = QLabel("")
        self.chart_info.setProperty("hint", True)
        ctrl_layout.addWidget(self.chart_info, 1)
        btn_table = QPushButton("표로 보기")
        btn_table.setCheckable(True)
        ctrl_layout.addWidget(btn_table)
        layout.addLayout(ctrl_layout)

        self.candle_chart = CandleChart()
        self.chart_table = setup_table(
            QTableWidget(),
            ["날짜", "시가", "고가", "저가", "종가", "거래량"],
            numeric=range(1, 6),
            empty="종목코드를 입력하고 차트를 조회하세요.",
        )
        stack = QStackedWidget()
        stack.addWidget(self.candle_chart)
        stack.addWidget(self.chart_table)
        btn_table.toggled.connect(lambda on: stack.setCurrentIndex(int(on)))
        layout.addWidget(stack, 1)
        return widget

    def _create_orderbook_tab(self):
        """호가 사다리 탭"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, SPACE_XS, 0, 0)

        ctrl_layout = QHBoxLayout()
        ctrl_layout.addWidget(QLabel("종목코드"))
        self.btn_hoga_load = QPushButton("호가 조회")
        self.btn_hoga_load.clicked.connect(self._load_orderbook)
        self.hoga_code_input = self._stock_code_input(self.btn_hoga_load.click)
        ctrl_layout.addWidget(self.hoga_code_input)
        ctrl_layout.addWidget(self.btn_hoga_load)
        self.hoga_info = QLabel("")
        self.hoga_info.setProperty("value", True)
        ctrl_layout.addWidget(self.hoga_info, 1)
        layout.addLayout(ctrl_layout)

        self.hoga_table = OrderBookLadder()
        self.hoga_table.price_activated.connect(self._fill_ticket_price)
        layout.addWidget(self.hoga_table, 1)
        return widget

    def _create_condition_tab(self):
        """조건검색 패널"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(make_section_header("조건검색"))

        ctrl_layout = QHBoxLayout()
        self.condition_combo = NoScrollComboBox()
        # 긴 조건식 이름이 좁은 창에서 실행 버튼을 밀어내지 않게 한다
        self.condition_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.condition_combo.setMinimumContentsLength(6)
        self.condition_combo.setPlaceholderText("조건식 목록을 불러오세요")
        self.condition_combo.setAccessibleName("조건식")
        ctrl_layout.addWidget(self.condition_combo, 1)

        btn_refresh = QPushButton("목록 갱신")
        btn_refresh.clicked.connect(self._load_conditions)
        ctrl_layout.addWidget(btn_refresh)

        btn_search = QPushButton("검색 실행")
        btn_search.clicked.connect(self._execute_condition)
        ctrl_layout.addWidget(btn_search)
        layout.addLayout(ctrl_layout)

        self.condition_table = setup_table(
            QTableWidget(),
            ["종목코드", "종목명", "현재가", "등락률", "거래량"],
            numeric=(2, 3, 4),
            empty="조건식을 고르고 검색을 실행하세요.",
        )
        self._wire_stock_table(self.condition_table)
        layout.addWidget(self.condition_table, 1)

        footer = QHBoxLayout()
        self.condition_info = QLabel("")
        self.condition_info.setProperty("hint", True)
        footer.addWidget(self.condition_info, 1)
        btn_apply = QPushButton("감시 종목으로 적용")
        btn_apply.setToolTip("검색 결과 상위 10개로 매매 화면의 종목 입력을 바꿉니다.")
        btn_apply.clicked.connect(self._apply_condition_result)
        footer.addWidget(btn_apply)
        layout.addLayout(footer)
        return widget

    def _create_ranking_tab(self):
        """순위 패널"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(make_section_header("순위"))

        ctrl_layout = QHBoxLayout()
        self.ranking_type = NoScrollComboBox()
        self.ranking_type.addItems(["거래량 상위", "상승률 상위", "하락률 상위"])
        self.ranking_type.setAccessibleName("순위 종류")
        ctrl_layout.addWidget(self.ranking_type)

        self.ranking_market = NoScrollComboBox()
        self.ranking_market.addItems(["전체", "코스피", "코스닥"])
        self.ranking_market.setAccessibleName("시장")
        ctrl_layout.addWidget(self.ranking_market)

        btn_load = QPushButton("순위 조회")
        btn_load.clicked.connect(self._load_ranking)
        ctrl_layout.addWidget(btn_load)
        ctrl_layout.addStretch()
        layout.addLayout(ctrl_layout)

        self.ranking_table = setup_table(
            QTableWidget(),
            ["순위", "종목코드", "종목명", "현재가", "등락률", "거래량"],
            numeric=(0, 3, 4, 5),
            widths=(48, 76, 120, 84, 72, 100),
            empty="순위 종류와 시장을 고르고 조회하세요.",
        )
        self._wire_stock_table(self.ranking_table)
        layout.addWidget(self.ranking_table, 1)
        return widget

    def _wire_stock_table(self, table):
        table.setMinimumHeight(180)
        table.itemSelectionChanged.connect(lambda: self._link_selected_stock(table))
        table.cellDoubleClicked.connect(
            lambda _row, _column: self._open_chart_for_selection(table)
        )
