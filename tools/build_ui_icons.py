"""Draw the QSS control icons and embed them as a Qt resource module.

QSS can only reference image files, and a loose asset folder would need extra
PyInstaller ``datas`` handling. This developer tool draws the check mark and
chevrons, then compiles them into ``app/support/ui_icons_rc.py`` with
``pyside6-rcc``. Run it only when an icon changes:

    python tools/build_ui_icons.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QGuiApplication,
    QImage,
    QPainter,
    QPen,
    QPolygonF,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.support.theme import TOKENS  # noqa: E402

TARGET = ROOT / "app" / "support" / "ui_icons_rc.py"

# 12x12 design grid
CHECK = [(2.2, 6.3), (4.9, 8.9), (9.8, 3.4)]
UP = [(3.0, 7.5), (6.0, 4.5), (9.0, 7.5)]
DOWN = [(3.0, 4.5), (6.0, 7.5), (9.0, 4.5)]
CLOSE = [(3.2, 3.2), (8.8, 8.8), (6.0, 6.0), (8.8, 3.2), (3.2, 8.8)]
FLOAT = [(3.0, 3.0), (9.0, 3.0), (9.0, 9.0), (3.0, 9.0), (3.0, 3.0)]


def _draw(path: Path, points, color: str, ratio: int) -> None:
    image = QImage(12 * ratio, 12 * ratio, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(ratio, ratio)
    pen = QPen(QColor(color), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))
    painter.end()
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(path))


def main() -> int:
    rcc = shutil.which("pyside6-rcc")
    if rcc is None:
        print("pyside6-rcc not found on PATH")
        return 1
    _app = QGuiApplication([])
    icons = [("check", CHECK, TOKENS["dark"]["on_accent"])]
    for theme in ("dark", "light"):
        muted = TOKENS[theme]["text_muted"]
        icons += [
            (f"{theme}/up", UP, muted),
            (f"{theme}/down", DOWN, muted),
            (f"{theme}/close", CLOSE, muted),
            (f"{theme}/float", FLOAT, muted),
        ]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        files = []
        for name, points, color in icons:
            for ratio, suffix in ((1, ""), (2, "@2x")):
                rel = f"{name}{suffix}.png"
                _draw(root / rel, points, color, ratio)
                files.append(f"<file>{rel}</file>")
        qrc = root / "ui.qrc"
        qrc.write_text(
            f'<RCC><qresource prefix="/ktui">{"".join(files)}</qresource></RCC>',
            encoding="utf-8",
        )
        subprocess.run([rcc, str(qrc), "-o", str(TARGET)], check=True)
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
