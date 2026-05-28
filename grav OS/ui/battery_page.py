"""
PowerGuard OS Monitor - Battery Analytics Page
Detailed battery stats with history graph, discharge rate, and charge estimation.
"""

import pyqtgraph as pg
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from ui.widgets import SectionHeader, StatCard, make_card, StatusBadge
from database.db_manager import DatabaseManager
from monitoring.battery_monitor import BatteryMonitor, BatterySnapshot
from utils.constants import (
    BATTERY_WARNING, BATTERY_CRITICAL,
    COLOR_ACCENT_GREEN, COLOR_ACCENT_AMBER, COLOR_ACCENT_RED, COLOR_ACCENT_BLUE
)


class BatteryPage(QWidget):
    """Full battery analytics page."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        
        # In-memory history cache to allow smooth real-time scrolling and prevent stretching
        import collections
        self._hist_data = collections.deque(maxlen=60)
        self._rate_data = collections.deque(maxlen=60)
        
        self._build_ui()
        self._load_history()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Header
        hdr = QHBoxLayout()
        hdr.addWidget(SectionHeader("Battery Analytics"))
        hdr.addStretch()
        self._charge_badge = StatusBadge("Discharging", "default")
        hdr.addWidget(self._charge_badge)
        root.addLayout(hdr)

        # Top stat cards
        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setSpacing(12)
        grid.setContentsMargins(0, 0, 0, 0)

        self._pct_card    = StatCard("Current Level",    "--",   "",            COLOR_ACCENT_GREEN, True)
        self._time_card   = StatCard("Time Remaining",   "--",   "estimated",   COLOR_ACCENT_BLUE)
        self._rate_card   = StatCard("Discharge Rate",   "--",   "%/hour",      COLOR_ACCENT_AMBER)
        self._charge_card = StatCard("Time to Full",     "--",   "when charging", "#9C27B0")

        grid.addWidget(self._pct_card,    0, 0)
        grid.addWidget(self._time_card,   0, 1)
        grid.addWidget(self._rate_card,   0, 2)
        grid.addWidget(self._charge_card, 0, 3)
        root.addWidget(grid_widget)

        # ── Battery history graph ──────────────────────────────────────
        hist_card = make_card()
        hist_layout = QVBoxLayout(hist_card)
        hist_layout.setContentsMargins(16, 14, 16, 14)
        hist_layout.setSpacing(8)

        hist_lbl = QLabel("Battery Level History (last 60 readings)")
        hist_lbl.setObjectName("cardTitle")
        hist_layout.addWidget(hist_lbl)

        self._hist_plot = pg.PlotWidget()
        self._hist_plot.setBackground("#151820")
        self._hist_plot.setMinimumHeight(180)
        self._hist_plot.showGrid(x=True, y=True, alpha=0.15)
        self._hist_plot.getAxis("left").setTextPen(QColor("#6B7280"))
        self._hist_plot.getAxis("bottom").setTextPen(QColor("#6B7280"))
        self._hist_plot.setLabel("left", "Battery %", color="#6B7280")
        self._hist_plot.setYRange(0, 100, padding=0.05)
        self._hist_plot.setXRange(0, 59, padding=0)
        self._hist_plot.setMouseEnabled(x=False, y=False)
        self._hist_plot.setMenuEnabled(False)

        # Threshold lines
        warn_line = pg.InfiniteLine(
            pos=BATTERY_WARNING, angle=0,
            pen=pg.mkPen(color="#FFB300", width=1, style=Qt.PenStyle.DashLine)
        )
        crit_line = pg.InfiniteLine(
            pos=BATTERY_CRITICAL, angle=0,
            pen=pg.mkPen(color="#FF5252", width=1, style=Qt.PenStyle.DashLine)
        )
        self._hist_plot.addItem(warn_line)
        self._hist_plot.addItem(crit_line)

        # Curve
        pen = pg.mkPen(color=COLOR_ACCENT_GREEN, width=2)
        brush = pg.mkBrush(color=QColor(COLOR_ACCENT_GREEN).darker(400))
        self._hist_curve = self._hist_plot.plot([], pen=pen, fillLevel=0, brush=brush)

        hist_layout.addWidget(self._hist_plot)

        # Threshold legend
        legend_row = QHBoxLayout()
        for color, text in [
            ("#FFB300", "— Warning (30%)"),
            ("#FF5252", "— Critical (15%)"),
        ]:
            lbl = QLabel(f"<span style='color:{color}'>{text}</span>")
            lbl.setObjectName("subValue")
            legend_row.addWidget(lbl)
        legend_row.addStretch()
        hist_layout.addLayout(legend_row)

        root.addWidget(hist_card)

        # ── Discharge rate graph ───────────────────────────────────────
        rate_card = make_card()
        rate_layout = QVBoxLayout(rate_card)
        rate_layout.setContentsMargins(16, 14, 16, 14)
        rate_layout.setSpacing(8)

        rate_lbl = QLabel("Discharge Rate History (%/hr)")
        rate_lbl.setObjectName("cardTitle")
        rate_layout.addWidget(rate_lbl)

        self._rate_plot = pg.PlotWidget()
        self._rate_plot.setBackground("#151820")
        self._rate_plot.setMinimumHeight(120)
        self._rate_plot.showGrid(x=True, y=True, alpha=0.15)
        self._rate_plot.getAxis("left").setTextPen(QColor("#6B7280"))
        self._rate_plot.getAxis("bottom").setTextPen(QColor("#6B7280"))
        self._rate_plot.setMouseEnabled(x=False, y=False)
        self._rate_plot.setMenuEnabled(False)
        self._rate_plot.setXRange(0, 59, padding=0)

        rate_pen = pg.mkPen(color=COLOR_ACCENT_AMBER, width=2)
        rate_brush = pg.mkBrush(color=QColor(COLOR_ACCENT_AMBER).darker(500))
        self._rate_curve = self._rate_plot.plot([], pen=rate_pen, fillLevel=0, brush=rate_brush)

        rate_layout.addWidget(self._rate_plot)
        root.addWidget(rate_card)

        root.addStretch()

    def _load_history(self):
        """Load saved battery history from DB into deques and graphs."""
        history = self._db.get_battery_history(60)
        self._hist_data.clear()
        self._rate_data.clear()
        
        pcts = [row["percentage"] for row in history] if history else []
        rates = [row["discharge_rate"] or 0 for row in history] if history else []
        
        if pcts:
            self._hist_data.extend(pcts[-60:])
            self._rate_data.extend(rates[-60:])
            
        if self._hist_data:
            x_data = list(range(60 - len(self._hist_data), 60))
            self._hist_curve.setData(x_data, list(self._hist_data))
            self._rate_curve.setData(x_data, list(self._rate_data))

    # ── Public update slot ─────────────────────────────────────────────────

    def update_battery(self, snap: BatterySnapshot):
        """Refresh all battery widgets with new snapshot."""
        pct = snap.percentage

        # Color for level
        if pct <= BATTERY_CRITICAL:
            accent = COLOR_ACCENT_RED
        elif pct <= BATTERY_WARNING:
            accent = COLOR_ACCENT_AMBER
        else:
            accent = COLOR_ACCENT_GREEN

        self._pct_card.update(
            f"{pct:.1f}%",
            subtitle="Charging" if snap.is_charging else "Discharging",
            bar_value=int(pct),
            accent=accent,
        )

        if snap.is_charging:
            t = BatteryMonitor.format_time(snap.time_to_full_seconds)
            self._time_card.update("--", subtitle="Not applicable while charging", accent=COLOR_ACCENT_BLUE)
            self._charge_card.update(t, subtitle="time to 100%", accent="#9C27B0")
            self._charge_badge.set_style("charging")
            self._charge_badge.setText("⚡ Charging")
        else:
            t = BatteryMonitor.format_time(snap.time_left_seconds)
            self._time_card.update(t, subtitle="estimated remaining", accent=COLOR_ACCENT_BLUE)
            self._charge_card.update("--", subtitle="not charging")
            badge_style = "critical" if pct <= BATTERY_CRITICAL else ("warning" if pct <= BATTERY_WARNING else "normal")
            self._charge_badge.set_style(badge_style)
            self._charge_badge.setText("🔋 Discharging")

        self._rate_card.update(
            f"{snap.discharge_rate:.1f}",
            subtitle="%/hour drain rate",
            accent=COLOR_ACCENT_AMBER,
        )

        # Append live reading to the deques (smooth real-time updates every 3 seconds!)
        self._hist_data.append(pct)
        self._rate_data.append(snap.discharge_rate)
            
        x_data = list(range(60 - len(self._hist_data), 60))
        self._hist_curve.setData(x_data, list(self._hist_data))
        self._rate_curve.setData(x_data, list(self._rate_data))
