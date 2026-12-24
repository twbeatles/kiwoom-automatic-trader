"""Market data tabs mixin for KiwoomProTrader."""

import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from app.support.components.tables import set_cell
from app.support.theme import table_status_color
from app.support.worker import Worker

from ._typing import TraderMixinBase


class MarketDataTabsMixin(TraderMixinBase):
    _hoga_loaded_code: str

    # -- 종목 연동 ------------------------------------------------------

    def _remember_quote(self, stock) -> None:
        """조회한 종목명/현재가를 티켓·차트 제목에서 재사용한다."""
        code = str(stock.get("code", "") or "")
        if code:
            self._stock_quote_cache[code] = {
                "name": str(stock.get("name", "") or ""),
                "price": int(stock.get("current_price", 0) or 0),
                "at": time.monotonic(),
            }

    def _stock_label(self, code) -> str:
        info = (
            self.universe.get(code)
            or self.external_positions.get(code)
            or self._stock_quote_cache.get(code)
            or {}
        )
        name = str(info.get("name", "") or "")
        return f"{name} ({code})" if name and name != code else str(code)

    def _fill_quote_cells(self, table, row, first_column, stock) -> None:
        """종목명·현재가·등락률·거래량 셀 (등락 부호는 색+기호로 표시)."""
        rate = float(stock["change_rate"] or 0.0)
        color = None
        if rate:
            color = table_status_color(
                self.current_theme, "profit_up" if rate > 0 else "profit_down"
            )
        set_cell(table, row, first_column, stock["name"])
        set_cell(
            table, row, first_column + 1, f"{stock['current_price']:,}", color=color
        )
        set_cell(table, row, first_column + 2, f"{rate:+.2f}%", color=color)
        set_cell(table, row, first_column + 3, f"{stock['volume']:,}")

    def _recolor_quote_table(self, table) -> None:
        """테마 전환 시 현재가·등락률 색을 다시 칠한다."""
        rate_column = table.columnCount() - 2
        for row in range(table.rowCount()):
            item = table.item(row, rate_column)
            text = item.text() if item is not None else ""
            if text in ("", "+0.00%"):
                continue
            role = "profit_down" if text.startswith("-") else "profit_up"
            color = table_status_color(self.current_theme, role)
            for column in (rate_column - 1, rate_column):
                cell = table.item(row, column)
                if cell is not None:
                    set_cell(table, row, column, cell.text(), color=color)

    def _selected_stock_code(self, table) -> str:
        """선택한 행의 종목코드 (셀 텍스트 또는 UserRole)."""
        row = table.currentRow()
        if row < 0 or not table.selectedItems():
            return ""
        for column in range(min(2, table.columnCount())):
            item = table.item(row, column)
            if item is None:
                continue
            for value in (item.data(Qt.ItemDataRole.UserRole), item.text()):
                text = str(value or "").strip()
                if len(text) == 6 and text.isdigit():
                    return text
        return ""

    def _link_selected_stock(self, table) -> None:
        """표에서 고른 종목을 차트·호가·주문 티켓에 함께 입력한다."""
        code = self._selected_stock_code(table)
        if not code:
            return
        for attr in ("chart_code_input", "hoga_code_input", "ticket_code"):
            field = getattr(self, attr, None)
            if field is not None and field.text() != code:
                field.setText(code)

    def _open_chart_for_selection(self, table) -> None:
        if not self._selected_stock_code(table):
            return
        self._link_selected_stock(table)
        self.explore_tabs.setCurrentIndex(1)
        self.btn_chart_load.click()

    # -- 조회 -----------------------------------------------------------

    def _load_chart(self):
        """차트 데이터 조회 (비동기)."""
        if not self.rest_client:
            self._notice_or_log("warning", "시세를 조회하려면 먼저 API에 연결하세요.")
            return

        code = self.chart_code_input.text().strip()
        chart_type = self.chart_type_combo.currentText()

        btn = self.sender()
        if isinstance(btn, QPushButton):
            btn.setEnabled(False)
            btn.setText("조회 중...")

        def worker_fn():
            if "일봉" in chart_type:
                return self.rest_client.get_daily_chart(code, 60)
            if "주봉" in chart_type:
                return self.rest_client.get_weekly_chart(code, 52)
            interval = int(chart_type.replace("분봉", ""))
            return self.rest_client.get_minute_chart(code, interval, 60)

        def on_complete(data):
            if isinstance(btn, QPushButton):
                btn.setEnabled(True)
                btn.setText("차트 조회")

            if not data:
                # 이전 종목 차트를 남겨 두면 다른 종목으로 오인한다
                self.candle_chart.set_candles([])
                self.chart_table.setRowCount(0)
                self.chart_info.setText("")
                self._notice_or_log("warning", f"차트 데이터가 없습니다: {code}")
                return

            self.candle_chart.set_candles(data)
            self.chart_table.setUpdatesEnabled(False)
            try:
                self.chart_table.setRowCount(len(data))
                for i, candle in enumerate(data):
                    items = [
                        getattr(candle, "date", "") or getattr(candle, "time", ""),
                        f"{candle.open_price:,}",
                        f"{candle.high_price:,}",
                        f"{candle.low_price:,}",
                        f"{candle.close_price:,}",
                        f"{candle.volume:,}",
                    ]
                    for j, text in enumerate(items):
                        set_cell(self.chart_table, i, j, text)
            finally:
                self.chart_table.setUpdatesEnabled(True)

            self.chart_info.setText(
                f"{self._stock_label(code)} {chart_type}, 최근 {len(data)}개"
            )
            self.log(f"차트 조회 완료: {code} ({chart_type})")

        def on_error(e):
            if isinstance(btn, QPushButton):
                btn.setEnabled(True)
                btn.setText("차트 조회")
            self._notice_or_log("error", f"차트 조회 실패: {e}")

        worker = Worker(worker_fn)
        worker.signals.finished.connect(on_complete)
        worker.signals.error.connect(on_error)
        self.threadpool.start(worker)

    def _load_orderbook(self):
        """호가 데이터 조회 (비동기)."""
        if not self.rest_client:
            self._notice_or_log("warning", "시세를 조회하려면 먼저 API에 연결하세요.")
            return

        code = self.hoga_code_input.text().strip()
        btn = self.sender()
        if isinstance(btn, QPushButton):
            btn.setEnabled(False)
            btn.setText("조회 중...")

        def worker_fn():
            return self.rest_client.get_order_book(code)

        def on_complete(ob):
            if isinstance(btn, QPushButton):
                btn.setEnabled(True)
                btn.setText("호가 조회")

            if not ob:
                self.hoga_table.setRowCount(0)
                self._hoga_loaded_code = ""
                self.hoga_info.setText("")
                self._notice_or_log("warning", f"호가 데이터가 없습니다: {code}")
                return

            self.hoga_table.set_book(ob)
            self._hoga_loaded_code = code
            self.hoga_info.setText(
                f"{self._stock_label(code)}  매도잔량 {ob.total_ask_volume:,} / "
                f"매수잔량 {ob.total_bid_volume:,}"
            )
            self.log(f"호가 조회 완료: {code}")

        def on_error(e):
            if isinstance(btn, QPushButton):
                btn.setEnabled(True)
                btn.setText("호가 조회")
            self._notice_or_log("error", f"호가 조회 실패: {e}")

        worker = Worker(worker_fn)
        worker.signals.finished.connect(on_complete)
        worker.signals.error.connect(on_error)
        self.threadpool.start(worker)

    def _load_conditions(self):
        """조건식 목록 조회."""
        if not self.rest_client:
            self._notice_or_log("warning", "시세를 조회하려면 먼저 API에 연결하세요.")
            return

        sender = self.sender()
        btn = sender if isinstance(sender, QPushButton) else None
        if btn:
            btn.setEnabled(False)
            btn.setText("조회 중...")

        worker = Worker(self.rest_client.get_condition_list)

        def on_complete(conditions):
            if btn:
                btn.setEnabled(True)
                btn.setText("목록 갱신")
            self.condition_combo.clear()
            for cond in conditions or []:
                self.condition_combo.addItem(f"{cond['index']}: {cond['name']}", cond)
            self.log(f"조건식 {len(conditions or [])}개 로드")

        def on_error(e):
            if btn:
                btn.setEnabled(True)
                btn.setText("목록 갱신")
            self._notice_or_log("error", f"조건식 조회 실패: {e}")

        worker.signals.result.connect(on_complete)
        worker.signals.error.connect(on_error)
        self.threadpool.start(worker)

    def _execute_condition(self):
        """조건검색 실행."""
        if not self.rest_client:
            self._notice_or_log("warning", "시세를 조회하려면 먼저 API에 연결하세요.")
            return

        cond_data = self.condition_combo.currentData()
        if not cond_data:
            self._notice_or_log("info", "목록 갱신으로 조건식을 불러온 뒤 선택하세요.")
            return

        sender = self.sender()
        btn = sender if isinstance(sender, QPushButton) else None
        if btn:
            btn.setEnabled(False)
            btn.setText("검색 중...")

        worker = Worker(
            self.rest_client.search_by_condition, cond_data["index"], cond_data["name"]
        )

        def on_complete(results):
            if btn:
                btn.setEnabled(True)
                btn.setText("검색 실행")
            results = results or []
            self.condition_table.setUpdatesEnabled(False)
            try:
                self.condition_table.setRowCount(len(results))
                for i, stock in enumerate(results):
                    self._remember_quote(stock)
                    set_cell(self.condition_table, i, 0, stock["code"])
                    self._fill_quote_cells(self.condition_table, i, 1, stock)
            finally:
                self.condition_table.setUpdatesEnabled(True)

            self.condition_info.setText(f"{len(results)}개 종목 검색됨")
            self.log(f"조건검색 완료: {len(results)}개")
            refresh_candidates = getattr(
                self, "_refresh_candidate_universe_state", None
            )
            if callable(refresh_candidates):
                refresh_candidates()

        def on_error(e):
            if btn:
                btn.setEnabled(True)
                btn.setText("검색 실행")
            self._notice_or_log("error", f"조건검색 실패: {e}")

        worker.signals.result.connect(on_complete)
        worker.signals.error.connect(on_error)
        self.threadpool.start(worker)

    def _apply_condition_result(self):
        """조건검색 결과를 감시 종목에 반영."""
        codes = []
        for i in range(self.condition_table.rowCount()):
            item = self.condition_table.item(i, 0)
            if item:
                codes.append(item.text())

        if codes:
            self.input_codes.setText(",".join(codes[:10]))
            self._notice_or_log(
                "success",
                f"감시 종목 입력을 검색 결과 {len(codes[:10])}개로 바꿨습니다.",
            )
        else:
            self._notice_or_log("info", "적용할 조건검색 결과가 없습니다.")

    def _load_ranking(self):
        """순위 정보 조회."""
        if not self.rest_client:
            self._notice_or_log("warning", "시세를 조회하려면 먼저 API에 연결하세요.")
            return

        ranking_type = self.ranking_type.currentText()
        market_idx = self.ranking_market.currentIndex()
        market = str(market_idx)

        sender = self.sender()
        btn = sender if isinstance(sender, QPushButton) else None
        if btn:
            btn.setEnabled(False)
            btn.setText("조회 중...")

        if "거래량" in ranking_type:
            worker = Worker(self.rest_client.get_volume_ranking, market, 30)
        elif "상승" in ranking_type:
            worker = Worker(self.rest_client.get_fluctuation_ranking, market, "1", 30)
        else:
            worker = Worker(self.rest_client.get_fluctuation_ranking, market, "2", 30)

        def on_complete(data):
            if btn:
                btn.setEnabled(True)
                btn.setText("순위 조회")
            data = data or []
            self.ranking_table.setUpdatesEnabled(False)
            try:
                self.ranking_table.setRowCount(len(data))
                for i, stock in enumerate(data):
                    self._remember_quote(stock)
                    set_cell(self.ranking_table, i, 0, stock["rank"])
                    set_cell(self.ranking_table, i, 1, stock["code"])
                    self._fill_quote_cells(self.ranking_table, i, 2, stock)
            finally:
                self.ranking_table.setUpdatesEnabled(True)

            self.log(f"{ranking_type} 조회 완료")
            refresh_candidates = getattr(
                self, "_refresh_candidate_universe_state", None
            )
            if callable(refresh_candidates):
                refresh_candidates()

        def on_error(e):
            if btn:
                btn.setEnabled(True)
                btn.setText("순위 조회")
            self._notice_or_log("error", f"순위 조회 실패: {e}")

        worker.signals.result.connect(on_complete)
        worker.signals.error.connect(on_error)
        self.threadpool.start(worker)
