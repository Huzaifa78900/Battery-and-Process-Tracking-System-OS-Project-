"""
PowerGuard OS Monitor - Reusable Widgets
Custom UI components used across all pages.
"""

from PyQt6.QtWidgets import (
    QFrame, QLabel, QVBoxLayout, QHBoxLayout, QProgressBar, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette


def make_card(parent=None) -> QFrame:
    """Return a styled card frame."""
    frame = QFrame(parent)
    frame.setObjectName("card")
    frame.setFrameShape(QFrame.Shape.StyledPanel)
    return frame


class StatCard(QFrame):
    """
    A compact statistics card showing a title, large value, subtitle,
    and an optional progress bar.
    """

    def __init__(self, title: str, value: str = "--", subtitle: str = "",
                 accent: str = "#4FC3F7", show_bar: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._accent = accent
        self._show_bar = show_bar

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        self._title_lbl = QLabel(title)
        self._title_lbl.setObjectName("cardTitle")
        layout.addWidget(self._title_lbl)

        self._value_lbl = QLabel(value)
        self._value_lbl.setObjectName("bigValue")
        self._value_lbl.setStyleSheet(f"color: {accent};")
        layout.addWidget(self._value_lbl)

        self._sub_lbl = QLabel(subtitle)
        self._sub_lbl.setObjectName("subValue")
        layout.addWidget(self._sub_lbl)

        if show_bar:
            self._bar = QProgressBar()
            self._bar.setRange(0, 100)
            self._bar.setValue(0)
            self._bar.setFixedHeight(6)
            layout.addWidget(self._bar)
        else:
            self._bar = None

    def update(self, value: str, subtitle: str = None, bar_value: int = None,
               accent: str = None):
        self._value_lbl.setText(value)
        if subtitle is not None:
            self._sub_lbl.setText(subtitle)
        if bar_value is not None and self._bar:
            self._bar.setValue(bar_value)
        if accent:
            self._value_lbl.setStyleSheet(f"color: {accent};")

    def set_bar_style(self, style: str):
        if self._bar:
            self._bar.setObjectName(style)
            self._bar.style().unpolish(self._bar)
            self._bar.style().polish(self._bar)


class SectionHeader(QLabel):
    """Bold page section title."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("sectionTitle")


class StatusBadge(QLabel):
    """Colored pill badge for mode/status display."""

    _COLORS = {
        "normal":    ("#00E676", "#0A2A1A"),
        "warning":   ("#FFB300", "#2A1E00"),
        "critical":  ("#FF5252", "#2A0A0A"),
        "charging":  ("#4FC3F7", "#0A1E2A"),
        "default":   ("#6B7280", "#1C2030"),
    }

    def __init__(self, text: str = "", style: str = "default", parent=None):
        super().__init__(text, parent)
        self.setObjectName("statusBadge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_style(style)

    def set_style(self, style: str):
        fg, bg = self._COLORS.get(style, self._COLORS["default"])
        self.setStyleSheet(
            f"QLabel {{ color: {fg}; background-color: {bg}; "
            f"border-radius: 8px; padding: 3px 10px; font-weight: bold; "
            f"font-size: 11px; }}"
        )
