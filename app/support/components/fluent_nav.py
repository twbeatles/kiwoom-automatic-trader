"""PySide6-native Fluent-style navigation rail (no qfluentwidgets dependency).

DESKTOP_UI_DESIGN_RULES Strict KTrain Profile (§9/§27.1)은 좌측 Fluent
Navigation을 요구하지만, 본 프로젝트는 PySide6 고정 + qfluentwidgets 미도입
결정(동일 import namespace 충돌, 규칙 §4)을 유지한다. 이 레일은 금지 패턴인
"QTabWidget 전체-앱 내비게이션"을 대체하는 동등 UX다: 상단 워크스페이스 목록
+ 하단 빠른 동작, QTabWidget(탭바 숨김)과 양방향 동기화.

스타일은 중앙 테마 엔진(app.support.theme)의 QSS 토큰으로만 입힌다.
이 파일에서 setStyleSheet()를 호출하지 않는다.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QFrame,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

NAV_ACTION_ORDER_TICKET = "order_ticket"
NAV_ACTION_THEME = "theme"

_RAIL_WIDTH = 148
_ICON_SIZE = 18

# 두 테마 배경 모두에서 3:1 이상인 중간 톤 (아이콘은 항상 라벨과 함께 쓴다)
_ICON_COLOR = "#7d8590"
_ICON_SELECTED = "#3b82f6"


def _icon_shapes(kind: int) -> list:
    """Stroke shapes on an 18x18 grid: ('line', points) or ('ellipse', rect)."""
    return [
        # 매매: 캔들 두 개
        [
            ("line", [(6, 2), (6, 5)]),
            ("line", [(4, 5), (8, 5), (8, 12), (4, 12), (4, 5)]),
            ("line", [(6, 12), (6, 16)]),
            ("line", [(12, 3), (12, 7)]),
            ("line", [(10, 7), (14, 7), (14, 11), (10, 11), (10, 7)]),
            ("line", [(12, 11), (12, 14)]),
        ],
        # 종목 탐색: 돋보기
        [("ellipse", (3, 3, 9, 9)), ("line", [(10.8, 10.8), (15.5, 15.5)])],
        # 포트폴리오: 원 그래프
        [("ellipse", (2.5, 2.5, 13, 13)), ("line", [(9, 2.5), (9, 9), (15.5, 9)])],
        # 인텔리전스: 기사
        [
            ("line", [(3, 3), (15, 3), (15, 15), (3, 15), (3, 3)]),
            ("line", [(6, 6.5), (12, 6.5)]),
            ("line", [(6, 9), (12, 9)]),
            ("line", [(6, 11.5), (10, 11.5)]),
        ],
        # 시스템: 조절 슬라이더
        [
            ("line", [(2.5, 5.5), (8, 5.5)]),
            ("line", [(12, 5.5), (15.5, 5.5)]),
            ("ellipse", (8, 3.5, 4, 4)),
            ("line", [(2.5, 12.5), (5, 12.5)]),
            ("line", [(9, 12.5), (15.5, 12.5)]),
            ("ellipse", (5, 10.5, 4, 4)),
        ],
    ][kind]


def _nav_pixmap(kind: int, color: str) -> QPixmap:
    ratio = 3  # 고배율에서도 선명하도록 크게 그려 축소한다
    pixmap = QPixmap(_ICON_SIZE * ratio, _ICON_SIZE * ratio)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.4)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    for shape, data in _icon_shapes(kind):
        if shape == "line":
            painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in data]))
        else:
            painter.drawEllipse(QRectF(*data))
    painter.end()
    return pixmap


def _nav_icon(kind: int) -> QIcon:
    icon = QIcon(_nav_pixmap(kind, _ICON_COLOR))
    icon.addPixmap(_nav_pixmap(kind, _ICON_SELECTED), QIcon.Mode.Selected)
    return icon


class FluentNavRail(QFrame):
    """좌측 워크스페이스 내비게이션 레일.

    상단 목록 클릭/Enter는 ``requested(index)`` 를, 하단 버튼은
    ``action_triggered(key)`` 를 방출한다. 프로그램적 선택 변경은
    시그널을 방출하지 않아 탭-레일 동기화 루프가 생기지 않는다.
    """

    requested = Signal(int)
    action_triggered = Signal(str)

    def __init__(self, labels: Sequence[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("fluentNav")
        self.setAccessibleName("워크스페이스 탐색")
        self.setFixedWidth(_RAIL_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(8)

        self._top = QListWidget(self)
        self._top.setObjectName("fluentNavList")
        self._top.setAccessibleName("워크스페이스 목록")
        self._top.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._top.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._top.setIconSize(QSize(_ICON_SIZE, _ICON_SIZE))
        self._top.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for index, label in enumerate(labels):
            item = QListWidgetItem(str(label))
            if index < 5:
                item.setIcon(_nav_icon(index))
            item.setToolTip(f"{label} (Alt+{index + 1})")
            self._top.addItem(item)
        if self._top.count() > 0:
            self._top.setCurrentRow(0)
        self._top.itemClicked.connect(self._on_top_item_activated)
        self._top.itemActivated.connect(self._on_top_item_activated)
        layout.addWidget(self._top, 1)

        layout.addStretch(0)

        self._ticket_btn = QPushButton("주문 티켓", self)
        self._ticket_btn.setObjectName("fluentNavAction")
        self._ticket_btn.setProperty("secondary_button", True)
        self._ticket_btn.setToolTip("주문 티켓 표시/숨기기")
        self._ticket_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ticket_btn.clicked.connect(
            lambda _checked=False: self.action_triggered.emit(NAV_ACTION_ORDER_TICKET)
        )
        layout.addWidget(self._ticket_btn)

        self._theme_btn = QPushButton("테마 전환", self)
        self._theme_btn.setObjectName("fluentNavAction")
        self._theme_btn.setProperty("secondary_button", True)
        self._theme_btn.setToolTip("다크/라이트 테마 전환")
        self._theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_btn.clicked.connect(
            lambda _checked=False: self.action_triggered.emit(NAV_ACTION_THEME)
        )
        layout.addWidget(self._theme_btn)

    def _on_top_item_activated(self, item) -> None:
        row = self._top.row(item)
        if 0 <= row < self._top.count():
            self.requested.emit(row)

    def set_scale(self, scale: float) -> None:
        """글자 크기 배율에 맞춰 폭과 아이콘을 함께 키운다."""
        icon = round(_ICON_SIZE * scale)
        self.setFixedWidth(round(_RAIL_WIDTH * scale))
        self._top.setIconSize(QSize(icon, icon))

    def set_current(self, index: int) -> None:
        """탭 동기화용 선택 반영 (시그널 방출 없음)."""
        try:
            target = int(index)
        except (TypeError, ValueError):
            return
        if 0 <= target < self._top.count() and target != self._top.currentRow():
            self._top.blockSignals(True)
            try:
                self._top.setCurrentRow(target)
            finally:
                self._top.blockSignals(False)

    def current(self) -> int:
        return self._top.currentRow()

    def labels(self) -> list:
        names = []
        for i in range(self._top.count()):
            item = self._top.item(i)
            if item is not None:
                names.append(item.text())
        return names
