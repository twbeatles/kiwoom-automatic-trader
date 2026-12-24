"""Shared table setup: alignment, empty state, and sign-safe selection.

Every data table goes through :func:`setup_table` so numbers line up on the
right, an empty table says what to do next, and wide tables scroll sideways
instead of squeezing their headers.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from shiboken6 import isValid

from app.support.design_tokens import SPACE_MD

ROW_HEIGHT = 30
ALIGN_NUMBER = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
ALIGN_TEXT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class _ForegroundDelegate(QStyledItemDelegate):
    """Keep an item's own color while its row is selected.

    Without this, selecting a row repaints profit/loss cells in the selection
    color and the sign cue disappears exactly when the user looks at it.
    """

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        brush = index.data(Qt.ItemDataRole.ForegroundRole)
        if brush is not None:
            option.palette.setBrush(QPalette.ColorRole.HighlightedText, brush)


def _add_empty_state(table: QTableWidget, text: str) -> None:
    """Centered message shown over the viewport while the table has no rows."""
    label = QLabel(text)
    label.setProperty("empty_state", True)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setWordWrap(True)
    label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    # 뷰포트 레이아웃이 크기를 맞추므로 파이썬 이벤트 필터가 필요 없다
    layout = QVBoxLayout(table.viewport())
    layout.setContentsMargins(SPACE_MD, 0, SPACE_MD, 0)
    layout.addWidget(label)
    model = table.model()

    def sync(*_args) -> None:
        # 표가 파괴되는 중에도 모델 신호가 올 수 있다
        if isValid(label) and isValid(model):
            label.setVisible(model.rowCount() == 0)

    model.rowsInserted.connect(sync)
    model.rowsRemoved.connect(sync)
    model.modelReset.connect(sync)
    sync()


def setup_table(
    table: QTableWidget,
    headers: Sequence[str],
    *,
    numeric: Iterable[int] = (),
    empty: str = "",
    widths: Sequence[int] | None = None,
) -> QTableWidget:
    """Apply the shared table contract.

    ``widths`` switches the table to fixed-start, user-resizable columns with
    a horizontal scroll bar; without it the columns share the width.
    """
    numeric_columns = frozenset(numeric)
    table.setColumnCount(len(headers))
    for column, title in enumerate(headers):
        item = QTableWidgetItem(str(title))
        item.setTextAlignment(ALIGN_NUMBER if column in numeric_columns else ALIGN_TEXT)
        item.setToolTip(str(title))
        table.setHorizontalHeaderItem(column, item)
    table.setProperty("numeric_columns", sorted(numeric_columns))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setItemDelegate(_ForegroundDelegate(table))
    vertical = table.verticalHeader()
    if vertical is not None:
        vertical.setVisible(False)
        vertical.setDefaultSectionSize(ROW_HEIGHT)
    header = table.horizontalHeader()
    if header is not None:
        header.setHighlightSections(False)
        if widths is None:
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        else:
            header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            header.setStretchLastSection(True)
            table.setProperty("base_widths", [int(width) for width in widths])
            for column, width in enumerate(widths):
                table.setColumnWidth(column, int(width))
    if empty:
        table.setProperty("empty_text", empty)
        _add_empty_state(table, empty)
    return table


def scale_table(table: QTableWidget, scale: float) -> None:
    """Grow rows and fixed columns with the font so numbers never clip."""
    vertical = table.verticalHeader()
    if vertical is not None:
        base = int(table.property("base_row_height") or ROW_HEIGHT)
        vertical.setDefaultSectionSize(round(base * scale))
    for column, width in enumerate(table.property("base_widths") or []):
        table.setColumnWidth(column, round(width * scale))


def set_cell(
    table: QTableWidget,
    row: int,
    column: int,
    text: object,
    *,
    color: str | None = None,
    data: object = None,
    tooltip: str | None = None,
) -> QTableWidgetItem:
    """Write a cell, reusing the existing item and the column alignment."""
    value = str(text)
    item = table.item(row, column)
    if item is None:
        item = QTableWidgetItem(value)
        numeric = table.property("numeric_columns") or []
        item.setTextAlignment(ALIGN_NUMBER if column in numeric else ALIGN_TEXT)
        table.setItem(row, column, item)
    elif item.text() != value:
        item.setText(value)
    if color is None:
        item.setData(Qt.ItemDataRole.ForegroundRole, None)
    else:
        item.setForeground(QColor(color))
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole, data)
    if tooltip is not None:
        item.setToolTip(tooltip)
    return item
