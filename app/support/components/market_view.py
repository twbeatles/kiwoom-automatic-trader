"""Market visuals drawn with QPainter: candle chart and order-book ladder.

No plotting dependency. Colors come from the theme tokens passed to
``set_theme`` and follow the Korean convention (up/bid red, down/ask blue).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from app.support.components.tables import setup_table
from app.support.theme import TOKENS

_AXIS_WIDTH = 76
_LABEL_HEIGHT = 22
_READOUT_HEIGHT = 24
_LEVELS = 10


def _tokens(theme: str) -> dict:
    return TOKENS.get(theme, TOKENS["dark"])


def format_candle_time(raw: object) -> str:
    """``20261224`` -> ``12/24``; ``20261224093000`` / ``093000`` -> ``09:30``."""
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if len(digits) == 8:
        return f"{digits[4:6]}/{digits[6:8]}"
    if len(digits) == 14:
        return f"{digits[8:10]}:{digits[10:12]}"
    if len(digits) == 6:
        return f"{digits[0:2]}:{digits[2:4]}"
    return str(raw or "")


def _candle_time(candle: Any) -> str:
    return str(getattr(candle, "date", "") or getattr(candle, "time", "") or "")


class CandleChart(QWidget):
    """Price candles over volume bars, with a crosshair readout."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._candles: list = []
        self._theme = "dark"
        self._hover: int | None = None
        self._message = "종목코드를 입력하고 차트를 조회하세요."
        self.setMouseTracking(True)
        self.setMinimumHeight(220)
        self.setAccessibleName("캔들 차트")

    def set_theme(self, theme: str) -> None:
        self._theme = theme
        self.update()

    def set_candles(self, newest_first: Sequence[Any]) -> None:
        """Accept the REST order (newest first) and draw left to right."""
        self._candles = [
            c
            for c in reversed(list(newest_first))
            if int(getattr(c, "high_price", 0) or 0) > 0
            and int(getattr(c, "low_price", 0) or 0) > 0
        ]
        self._hover = None
        if not self._candles:
            self._message = "표시할 차트 데이터가 없습니다."
            self.setAccessibleDescription(self._message)
        else:
            last = self._candles[-1]
            self.setAccessibleDescription(
                f"{len(self._candles)}개 봉, 마지막 종가 {last.close_price:,}원"
            )
        self.update()

    def candles(self) -> list:
        """Candles in drawing order (oldest first)."""
        return list(self._candles)

    # -- geometry ---------------------------------------------------------
    def _plot(self) -> QRectF:
        return QRectF(
            8,
            _READOUT_HEIGHT,
            max(1.0, self.width() - _AXIS_WIDTH - 8.0),
            max(1.0, self.height() - _READOUT_HEIGHT - _LABEL_HEIGHT),
        )

    def index_at(self, x: float) -> int | None:
        plot = self._plot()
        if not self._candles or not plot.left() <= x <= plot.right():
            return None
        step = plot.width() / len(self._candles)
        return min(len(self._candles) - 1, max(0, int((x - plot.left()) / step)))

    def mouseMoveEvent(self, event):
        index = self.index_at(event.position().x())
        if index != self._hover:
            self._hover = index
            self.update()

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    # -- painting ---------------------------------------------------------
    def paintEvent(self, event):
        t = _tokens(self._theme)
        painter = QPainter(self)
        muted = QColor(t["text_muted"])
        if not self._candles:
            painter.setPen(muted)
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                self._message,
            )
            painter.end()
            return

        plot = self._plot()
        price_area = QRectF(plot)
        price_area.setHeight(plot.height() * 0.76)
        volume_top = price_area.bottom() + 10
        volume_height = max(1.0, plot.bottom() - volume_top)

        high = max(c.high_price for c in self._candles)
        low = min(c.low_price for c in self._candles)
        margin = max(1.0, (high - low) * 0.05)
        top, bottom = high + margin, low - margin
        max_volume = max(int(c.volume or 0) for c in self._candles) or 1

        def y_of(price: float) -> float:
            return price_area.bottom() - (price - bottom) / (top - bottom) * (
                price_area.height()
            )

        axis_left = plot.right() + 6
        axis_flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        for i in range(5):
            price = bottom + (top - bottom) * i / 4
            y = y_of(price)
            painter.setPen(QPen(QColor(t["surface_2"]), 1))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(muted)
            painter.drawText(
                QRectF(axis_left, y - 9, _AXIS_WIDTH - 6, 18),
                axis_flags,
                f"{int(round(price)):,}",
            )

        step = plot.width() / len(self._candles)
        body = max(1.0, min(14.0, step * 0.68))
        label_every = max(1, int(64 / step) + 1)
        for i, candle in enumerate(self._candles):
            center = plot.left() + step * (i + 0.5)
            rising = candle.close_price >= candle.open_price
            color = QColor(t["up"] if rising else t["down"])
            painter.setPen(QPen(color, 1))
            painter.drawLine(
                QPointF(center, y_of(candle.high_price)),
                QPointF(center, y_of(candle.low_price)),
            )
            y_open, y_close = y_of(candle.open_price), y_of(candle.close_price)
            painter.fillRect(
                QRectF(
                    center - body / 2,
                    min(y_open, y_close),
                    body,
                    max(1.0, abs(y_open - y_close)),
                ),
                color,
            )
            bar = int(candle.volume or 0) / max_volume * volume_height
            faded = QColor(color)
            faded.setAlpha(120)
            painter.fillRect(
                QRectF(center - body / 2, plot.bottom() - bar, body, bar), faded
            )
            if i % label_every == 0:
                painter.setPen(muted)
                painter.drawText(
                    QRectF(center - 32, plot.bottom() + 2, 64, _LABEL_HEIGHT - 2),
                    Qt.AlignmentFlag.AlignCenter,
                    format_candle_time(_candle_time(candle)),
                )

        # 마지막 종가 (축 위 태그)
        last = self._candles[-1]
        last_y = y_of(last.close_price)
        tag = QColor(
            t["up_solid"] if last.close_price >= last.open_price else t["down_solid"]
        )
        painter.fillRect(QRectF(plot.right() + 2, last_y - 9, _AXIS_WIDTH - 4, 18), tag)
        painter.setPen(QColor(t["on_accent"]))
        painter.drawText(
            QRectF(axis_left, last_y - 9, _AXIS_WIDTH - 6, 18),
            axis_flags,
            f"{last.close_price:,}",
        )

        index = self._hover if self._hover is not None else len(self._candles) - 1
        focus = self._candles[index]
        if self._hover is not None:
            painter.setPen(QPen(muted, 1, Qt.PenStyle.DashLine))
            x = plot.left() + step * (index + 0.5)
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            y = y_of(focus.close_price)
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        painter.setPen(QColor(t["text"]))
        painter.drawText(
            QRectF(8, 0, self.width() - 16, _READOUT_HEIGHT - 4),
            axis_flags,
            self.readout(index),
        )
        painter.end()

    def readout(self, index: int) -> str:
        """OHLCV line for the candle at *index* (with change vs previous close)."""
        candle = self._candles[index]
        parts = [
            format_candle_time(_candle_time(candle)),
            f"시 {candle.open_price:,}",
            f"고 {candle.high_price:,}",
            f"저 {candle.low_price:,}",
            f"종 {candle.close_price:,}",
        ]
        if index > 0 and self._candles[index - 1].close_price > 0:
            previous = self._candles[index - 1].close_price
            change = (candle.close_price - previous) / previous * 100
            parts.append(f"({change:+.2f}%)")
        parts.append(f"거래량 {int(candle.volume or 0):,}")
        return "  ".join(parts)


class _LadderDelegate(QStyledItemDelegate):
    """Fill quantity cells with a bar proportional to the largest quantity."""

    def __init__(self, table: "OrderBookLadder") -> None:
        super().__init__(table)
        self._table = table

    def paint(self, painter, option, index):
        t = _tokens(self._table.theme)
        ask_side = index.row() < _LEVELS
        rect = QRectF(option.rect)
        if index.column() == 1:
            painter.fillRect(rect, QColor(t["down_soft"] if ask_side else t["up_soft"]))
        else:
            ratio = float(index.data(Qt.ItemDataRole.UserRole) or 0.0)
            if ratio > 0:
                width = max(2.0, (rect.width() - 4) * min(1.0, ratio))
                # 막대는 가운데 가격 열에서 바깥쪽으로 자란다
                left = rect.right() - width if index.column() == 0 else rect.left()
                painter.fillRect(
                    QRectF(left, rect.top() + 3, width, rect.height() - 6),
                    QColor(t["down_soft"] if ask_side else t["up_soft"]),
                )
        super().paint(painter, option, index)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        t = _tokens(self._table.theme)
        color = QColor(t["text"])
        if index.column() == 1:
            color = QColor(t["down"] if index.row() < _LEVELS else t["up"])
        option.palette.setColor(QPalette.ColorRole.Text, color)
        option.palette.setColor(QPalette.ColorRole.HighlightedText, color)


class OrderBookLadder(QTableWidget):
    """Single price ladder: asks above, bids below, spread in the middle."""

    price_activated = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(0, 3, parent)
        self.theme = "dark"
        setup_table(
            self,
            ["매도잔량", "호가", "매수잔량"],
            empty="종목코드를 입력하고 호가를 조회하세요.",
        )
        center = Qt.AlignmentFlag.AlignCenter
        price_header = self.horizontalHeaderItem(1)
        if price_header is not None:
            price_header.setTextAlignment(center)
        self.setProperty("base_row_height", 24)
        self.verticalHeader().setDefaultSectionSize(24)
        self.setItemDelegate(_LadderDelegate(self))
        self.setAccessibleName("10단 호가")
        self.setToolTip("가격을 더블클릭하면 주문 티켓의 지정가로 입력됩니다.")
        self.cellDoubleClicked.connect(self._emit_price)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.viewport().update()

    def set_book(self, book: Any) -> None:
        """Render an ``OrderBook`` (index 0 = best quote on both sides)."""

        def level(values: Sequence[int], i: int) -> int:
            return int(values[i] or 0) if i < len(values) else 0

        volumes = [*book.ask_volumes[:_LEVELS], *book.bid_volumes[:_LEVELS]]
        largest = max((int(v or 0) for v in volumes), default=0) or 1
        self.setRowCount(_LEVELS * 2)
        for row in range(_LEVELS * 2):
            ask = row < _LEVELS
            i = _LEVELS - 1 - row if ask else row - _LEVELS
            price = level(book.ask_prices if ask else book.bid_prices, i)
            volume = level(book.ask_volumes if ask else book.bid_volumes, i)
            self._put(row, 1, f"{price:,}" if price else "-", price)
            side, other = (0, 2) if ask else (2, 0)
            self._put(row, side, f"{volume:,}" if volume else "", volume / largest)
            self._put(row, other, "", 0.0)
        self._center_spread()

    def _center_spread(self) -> None:
        middle = self.item(_LEVELS, 1)
        if middle is not None:
            self.scrollToItem(middle, QTableWidget.ScrollHint.PositionAtCenter)

    def resizeEvent(self, event) -> None:
        # 숨은 탭에서 채워진 뒤 처음 보일 때도 최우선 호가가 가운데 온다
        super().resizeEvent(event)
        self._center_spread()

    def _put(self, row: int, column: int, text: str, data: object) -> None:
        item = self.item(row, column)
        if item is None:
            item = QTableWidgetItem()
            align = {
                0: Qt.AlignmentFlag.AlignRight,
                1: Qt.AlignmentFlag.AlignHCenter,
                2: Qt.AlignmentFlag.AlignLeft,
            }[column]
            item.setTextAlignment(align | Qt.AlignmentFlag.AlignVCenter)
            self.setItem(row, column, item)
        item.setText(text)
        item.setData(Qt.ItemDataRole.UserRole, data)

    def _emit_price(self, row: int, _column: int) -> None:
        item = self.item(row, 1)
        price = int(item.data(Qt.ItemDataRole.UserRole) or 0) if item else 0
        if price > 0:
            self.price_activated.emit(price)
