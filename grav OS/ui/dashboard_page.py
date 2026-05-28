"""
PowerGuard OS Monitor - Dashboard Page
Home screen showing battery, CPU, RAM, and optimization mode at a glance.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QGridLayout, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QLinearGradient
import pyqtgraph as pg
import collections

from ui.widgets import StatCard, SectionHeader, StatusBadge, make_card
from database.db_manager import DatabaseManager
from utils.constants import (
    BATTERY_WARNING, BATTERY_CRITICAL,
    COLOR_ACCENT_BLUE, COLOR_ACCENT_GREEN, COLOR_ACCENT_AMBER, COLOR_ACCENT_RED,
    COLOR_BG_CARD, COLOR_BORDER
)


class MiniGraph(pg.PlotWidget):
    """Compact sparkline graph for CPU/RAM history."""

    def __init__(self, color: str = "#4FC3F7", parent=None):
        super().__init__(parent)
        self._color = color
        self._data = collections.deque(maxlen=60)

        self.setBackground("#151820")
        self.setMinimumHeight(70)
        self.setMaximumHeight(90)
        self.showGrid(x=False, y=False)
        self.getAxis("left").hide()
        self.getAxis("bottom").hide()
        self.setMouseEnabled(x=False, y=False)
        self.setMenuEnabled(False)
        self.getPlotItem().setContentsMargins(0, 0, 0, 0)

        pen = pg.mkPen(color=color, width=2)
        brush = pg.mkBrush(color=QColor(color).darker(300))
        self._curve = self.plot([], pen=pen, fillLevel=0, brush=brush)
        self.setYRange(0, 100, padding=0.1)
        self.setXRange(0, 59, padding=0)

    def push(self, value: float):
        self._data.append(value)
        x_data = list(range(60 - len(self._data), 60))
        self._curve.setData(x_data, list(self._data))

    def set_history(self, values: list[float]):
        self._data.clear()
        if values:
            self._data.extend(values[-60:])
        if self._data:
            x_data = list(range(60 - len(self._data), 60))
            self._curve.setData(x_data, list(self._data))


class BatteryGauge(QWidget):
    """Circular battery gauge drawn with QPainter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pct = 0.0
        self._charging = False
        self.setMinimumSize(140, 140)
        self.setMaximumSize(160, 160)

    def set_value(self, pct: float, charging: bool):
        self._pct = pct
        self._charging = charging
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        r = min(w, h) // 2 - 12

        # Background arc
        painter.setPen(QPen(QColor("#252A3A"), 10, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap))
        painter.drawArc(cx - r, cy - r, r * 2, r * 2, 225 * 16, -270 * 16)

        # Foreground arc
        if self._pct <= BATTERY_CRITICAL:
            color = QColor(COLOR_ACCENT_RED)
        elif self._pct <= BATTERY_WARNING:
            color = QColor(COLOR_ACCENT_AMBER)
        else:
            color = QColor(COLOR_ACCENT_GREEN)

        pen = QPen(color, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        span = int(-270 * 16 * (self._pct / 100.0))
        painter.drawArc(cx - r, cy - r, r * 2, r * 2, 225 * 16, span)

        # Center text
        painter.setPen(QColor("#E8EAF0"))
        font = QFont("Segoe UI", 20, QFont.Weight.Bold)
        painter.setFont(font)
        pct_text = f"{self._pct:.0f}%"
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, pct_text)

        # Charging icon below percentage
        if self._charging:
            painter.setPen(QColor(COLOR_ACCENT_BLUE))
            font2 = QFont("Segoe UI", 9)
            painter.setFont(font2)
            painter.drawText(self.rect().adjusted(0, 30, 0, 0),
                             Qt.AlignmentFlag.AlignCenter, "⚡ Charging")


class DashboardPage(QWidget):
    """
    Main home dashboard page.
    Shows battery gauge, mode badge, stat cards, and live graphs.
    """

    def __init__(self, db: DatabaseManager = None, parent=None):
        super().__init__(parent)
        self._db = db
        self._build_ui()
        self._load_history()

    def _load_history(self):
        if not self._db:
            return
        history = self._db.get_battery_history(60)
        if history:
            pcts = [row["percentage"] for row in history]
            self._bat_graph.set_history(pcts)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # ── Header row ──────────────────────────────────────────────────
        header = QHBoxLayout()
        title = SectionHeader("System Dashboard")
        header.addWidget(title)
        header.addStretch()
        self._mode_badge = StatusBadge("● Normal Mode", "normal")
        header.addWidget(self._mode_badge)
        root.addLayout(header)

        # ── Top row: Battery gauge + quick stats ──────────────────────
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        # Battery card
        bat_card = make_card()
        bat_layout = QVBoxLayout(bat_card)
        bat_layout.setContentsMargins(20, 16, 20, 16)
        bat_layout.setSpacing(8)

        bat_title = QLabel("Battery Status")
        bat_title.setObjectName("cardTitle")
        bat_layout.addWidget(bat_title)

        gauge_row = QHBoxLayout()
        self._gauge = BatteryGauge()
        gauge_row.addWidget(self._gauge, alignment=Qt.AlignmentFlag.AlignCenter)

        bat_info = QVBoxLayout()
        bat_info.setSpacing(10)
        self._bat_status_lbl = QLabel("Discharging")
        self._bat_status_lbl.setObjectName("subValue")
        self._bat_time_lbl   = QLabel("Time remaining: --")
        self._bat_time_lbl.setObjectName("subValue")
        self._bat_rate_lbl   = QLabel("Discharge rate: --")
        self._bat_rate_lbl.setObjectName("subValue")
        bat_info.addWidget(self._bat_status_lbl)
        bat_info.addWidget(self._bat_time_lbl)
        bat_info.addWidget(self._bat_rate_lbl)
        bat_info.addStretch()
        gauge_row.addLayout(bat_info)
        bat_layout.addLayout(gauge_row)
        top_row.addWidget(bat_card, stretch=2)

        # Quick stat cards grid
        stats_widget = QWidget()
        grid = QGridLayout(stats_widget)
        grid.setSpacing(12)

        self._cpu_card  = StatCard("CPU Usage",  "0%",   "0 cores active",   COLOR_ACCENT_BLUE,  True)
        self._ram_card  = StatCard("RAM Usage",  "0%",   "0 / 0 GB",         COLOR_ACCENT_GREEN, True)
        self._proc_card = StatCard("Processes",  "0",    "running",           "#9C27B0")
        self._freq_card = StatCard("CPU Freq",   "0 MHz","Clock speed",       COLOR_ACCENT_AMBER)

        grid.addWidget(self._cpu_card,  0, 0)
        grid.addWidget(self._ram_card,  0, 1)
        grid.addWidget(self._proc_card, 1, 0)
        grid.addWidget(self._freq_card, 1, 1)

        top_row.addWidget(stats_widget, stretch=3)
        root.addLayout(top_row)

        # ── Graph row ──────────────────────────────────────────────────
        graph_row = QHBoxLayout()
        graph_row.setSpacing(16)

        cpu_graph_card  = self._make_graph_card("CPU History", COLOR_ACCENT_BLUE)
        ram_graph_card  = self._make_graph_card("RAM History", COLOR_ACCENT_GREEN)
        bat_graph_card  = self._make_graph_card("Battery History", COLOR_ACCENT_AMBER)

        self._cpu_graph, cpu_w = cpu_graph_card
        self._ram_graph, ram_w = ram_graph_card
        self._bat_graph, bat_w = bat_graph_card

        graph_row.addWidget(cpu_w)
        graph_row.addWidget(ram_w)
        graph_row.addWidget(bat_w)
        root.addLayout(graph_row)

        # ── Optimization info strip ────────────────────────────────────
        info_card = make_card()
        info_layout = QHBoxLayout(info_card)
        info_layout.setContentsMargins(16, 10, 16, 10)

        self._opt_info_lbl = QLabel(
            "✅  System running in Normal Mode — No optimization required."
        )
        self._opt_info_lbl.setObjectName("subValue")
        self._opt_info_lbl.setStyleSheet("color: #00E676; font-size: 12px;")
        info_layout.addWidget(self._opt_info_lbl)
        info_layout.addStretch()

        self._last_action_lbl = QLabel("No recent optimization actions.")
        self._last_action_lbl.setObjectName("subValue")
        info_layout.addWidget(self._last_action_lbl)

        root.addWidget(info_card)

    def _make_graph_card(self, title: str, color: str):
        """Create a card containing a MiniGraph and return (graph, card_widget)."""
        card = make_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        lbl = QLabel(title)
        lbl.setObjectName("cardTitle")
        layout.addWidget(lbl)

        graph = MiniGraph(color)
        layout.addWidget(graph)
        return graph, card

    # ── Public update slots ────────────────────────────────────────────────

    def update_battery(self, snap):
        """Receive BatterySnapshot and refresh battery widgets."""
        pct = snap.percentage
        self._gauge.set_value(pct, snap.is_charging)

        status = "⚡ Charging" if snap.is_charging else "🔋 Discharging"
        self._bat_status_lbl.setText(status)

        from monitoring.battery_monitor import BatteryMonitor
        if snap.is_charging:
            t = BatteryMonitor.format_time(snap.time_to_full_seconds)
            self._bat_time_lbl.setText(f"Time to full: {t}")
        else:
            t = BatteryMonitor.format_time(snap.time_left_seconds)
            self._bat_time_lbl.setText(f"Time remaining: {t}")

        self._bat_rate_lbl.setText(f"Discharge rate: {snap.discharge_rate:.1f}%/hr")
        self._bat_graph.push(pct)

    def update_system(self, snap):
        """Receive SystemSnapshot and refresh system widgets."""
        self._cpu_card.update(
            f"{snap.cpu_percent:.0f}%",
            subtitle=f"{snap.cpu_cores} cores / {snap.cpu_threads} threads",
            bar_value=int(snap.cpu_percent),
            accent=COLOR_ACCENT_BLUE,
        )
        self._ram_card.update(
            f"{snap.ram_percent:.0f}%",
            subtitle=f"{snap.ram_used_gb:.1f} / {snap.ram_total_gb:.1f} GB",
            bar_value=int(snap.ram_percent),
            accent=COLOR_ACCENT_GREEN,
        )
        self._freq_card.update(f"{snap.cpu_freq_mhz:.0f} MHz")
        self._cpu_graph.push(snap.cpu_percent)
        self._ram_graph.push(snap.ram_percent)

    def update_processes(self, procs):
        self._proc_card.update(str(len(procs)))

    def update_mode(self, mode_str: str):
        """Update mode badge and info strip based on optimization mode."""
        mode_lower = mode_str.lower()
        if "emergency" in mode_lower or "critical" in mode_lower:
            self._mode_badge.set_style("critical")
            self._mode_badge.setText(f"🔴 {mode_str}")
            self._opt_info_lbl.setText(
                "🔴 EMERGENCY MODE — Suspending non-critical processes to save battery!"
            )
            self._opt_info_lbl.setStyleSheet("color: #FF5252; font-size: 12px; font-weight: bold;")
        elif "saver" in mode_lower or "warning" in mode_lower:
            self._mode_badge.set_style("warning")
            self._mode_badge.setText(f"🟡 {mode_str}")
            self._opt_info_lbl.setText(
                "🟡 POWER SAVER MODE — Reducing priority of high-CPU processes."
            )
            self._opt_info_lbl.setStyleSheet("color: #FFB300; font-size: 12px; font-weight: bold;")
        else:
            self._mode_badge.set_style("normal")
            self._mode_badge.setText("● Normal Mode")
            self._opt_info_lbl.setText(
                "✅ System running in Normal Mode — No optimization required."
            )
            self._opt_info_lbl.setStyleSheet("color: #00E676; font-size: 12px;")

    def update_last_action(self, action: str, proc_name: str):
        self._last_action_lbl.setText(
            f"Last action: {action} → {proc_name}"
        )
        self._last_action_lbl.setStyleSheet("color: #FFB300; font-size: 12px;")
