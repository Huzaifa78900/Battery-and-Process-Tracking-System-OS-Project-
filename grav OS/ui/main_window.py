"""
PowerGuard OS Monitor - Main Window
Assembles sidebar navigation, stacked pages, and system tray.
"""

import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame,
    QSystemTrayIcon, QMenu, QApplication, QSizePolicy
)
from PyQt6.QtCore import Qt, QSize, pyqtSlot
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QAction

from ui.styles import MAIN_STYLESHEET
from ui.dashboard_page import DashboardPage
from ui.process_page   import ProcessPage
from ui.battery_page   import BatteryPage
from ui.wishlist_page  import WishlistPage
from ui.logs_page      import LogsPage
from ui.settings_page  import SettingsPage
from database.db_manager import DatabaseManager
from monitoring.worker   import MonitorWorker
from utils.constants     import APP_NAME, APP_VERSION
from utils.logger        import get_logger

logger = get_logger(__name__)


def _make_icon_pixmap(char: str, color: str = "#4FC3F7", size: int = 32) -> QPixmap:
    """Generate a simple text-character icon pixmap."""
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QColor(color))
    font = QFont("Segoe UI Emoji", int(size * 0.55))
    p.setFont(font)
    p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, char)
    p.end()
    return px


class SidebarButton(QPushButton):
    """Navigation button in the sidebar."""

    def __init__(self, icon_char: str, label: str, parent=None):
        super().__init__(parent)
        self.setText(f"  {icon_char}   {label}")
        self.setObjectName("navBtn")
        self.setCheckable(True)
        self.setFixedHeight(42)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)


class MainWindow(QMainWindow):
    """
    Main application window.
    Layout: sidebar (left) + stacked pages (right).
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  v{APP_VERSION}")
        self.setMinimumSize(1100, 680)
        self.resize(1280, 760)
        self.setStyleSheet(MAIN_STYLESHEET)

        # Window icon
        icon_px = _make_icon_pixmap("⚡", "#4FC3F7", 64)
        self.setWindowIcon(QIcon(icon_px))

        # Core objects
        self._db = DatabaseManager()

        # Build UI
        self._build_ui()
        self._setup_tray()

        # Start monitoring worker
        self._worker = MonitorWorker(self._db, parent=self)
        self._connect_worker()
        self._worker.start()

        logger.info("MainWindow initialized and worker started.")

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = self._build_sidebar()
        root.addWidget(sidebar)

        # Stacked pages
        self._stack = QStackedWidget()
        self._stack.setContentsMargins(0, 0, 0, 0)

        self._dash_page     = DashboardPage(self._db)
        self._proc_page     = ProcessPage(self._db)
        self._bat_page      = BatteryPage(self._db)
        self._wish_page     = WishlistPage(self._db)
        self._logs_page     = LogsPage(self._db)
        self._settings_page = SettingsPage(self._db)

        for page in (
            self._dash_page, self._proc_page, self._bat_page,
            self._wish_page, self._logs_page, self._settings_page,
        ):
            self._stack.addWidget(page)

        root.addWidget(self._stack)

        # Show dashboard by default
        self._nav_btns[0].setChecked(True)
        self._stack.setCurrentIndex(0)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Logo / title area
        logo_area = QWidget()
        logo_area.setFixedHeight(68)
        logo_area.setStyleSheet("background-color: #0D0F14; border-bottom: 1px solid #252A3A;")
        logo_layout = QHBoxLayout(logo_area)
        logo_layout.setContentsMargins(16, 0, 16, 0)

        icon_lbl = QLabel("⚡")
        icon_lbl.setStyleSheet("font-size: 22px; color: #4FC3F7;")
        logo_layout.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title_main = QLabel("PowerGuard")
        title_main.setStyleSheet("font-size: 14px; font-weight: bold; color: #E8EAF0;")
        title_sub  = QLabel("OS Monitor")
        title_sub.setStyleSheet("font-size: 10px; color: #6B7280;")
        title_col.addWidget(title_main)
        title_col.addWidget(title_sub)
        logo_layout.addLayout(title_col)
        logo_layout.addStretch()
        layout.addWidget(logo_area)

        layout.addSpacing(8)

        # Nav buttons
        nav_items = [
            ("🏠", "Dashboard"),
            ("⚙", "Processes"),
            ("🔋", "Battery"),
            ("🛡", "Wishlist"),
            ("📋", "Logs"),
            ("⚙", "Settings"),
        ]

        self._nav_btns: list[SidebarButton] = []
        for i, (icon, label) in enumerate(nav_items):
            btn = SidebarButton(icon, label)
            btn.clicked.connect(lambda checked, idx=i: self._nav_to(idx))
            layout.addWidget(btn)
            self._nav_btns.append(btn)

        layout.addStretch()

        # Status strip at bottom of sidebar
        status_area = QWidget()
        status_area.setFixedHeight(80)
        status_area.setStyleSheet("border-top: 1px solid #252A3A;")
        status_layout = QVBoxLayout(status_area)
        status_layout.setContentsMargins(16, 10, 16, 10)
        status_layout.setSpacing(4)

        self._sidebar_mode_lbl = QLabel("● Normal Mode")
        self._sidebar_mode_lbl.setStyleSheet("color: #00E676; font-size: 11px; font-weight: bold;")
        status_layout.addWidget(self._sidebar_mode_lbl)

        self._sidebar_bat_lbl = QLabel("Battery: --")
        self._sidebar_bat_lbl.setStyleSheet("color: #6B7280; font-size: 11px;")
        status_layout.addWidget(self._sidebar_bat_lbl)

        layout.addWidget(status_area)
        return sidebar

    # ── Navigation ─────────────────────────────────────────────────────────

    def _nav_to(self, index: int):
        for i, btn in enumerate(self._nav_btns):
            btn.setChecked(i == index)
        self._stack.setCurrentIndex(index)

        # Refresh data when switching to relevant pages
        if index == 3:   # Wishlist
            self._wish_page.refresh()
        elif index == 4: # Logs
            self._logs_page.refresh()

    # ── Worker signal connections ──────────────────────────────────────────

    def _connect_worker(self):
        self._worker.battery_updated.connect(self._on_battery)
        self._worker.system_updated.connect(self._on_system)
        self._worker.processes_updated.connect(self._on_processes)
        self._worker.mode_changed.connect(self._on_mode_changed)
        self._worker.opt_action.connect(self._on_opt_action)

    @pyqtSlot(object)
    def _on_battery(self, snap):
        self._dash_page.update_battery(snap)
        self._bat_page.update_battery(snap)
        pct = snap.percentage
        icon = "⚡" if snap.is_charging else "🔋"
        self._sidebar_bat_lbl.setText(f"Battery: {icon} {pct:.0f}%")
        # Update tray tooltip
        if self._tray:
            self._tray.setToolTip(f"PowerGuard — Battery: {pct:.0f}%")

    @pyqtSlot(object)
    def _on_system(self, snap):
        self._dash_page.update_system(snap)

    @pyqtSlot(list)
    def _on_processes(self, procs):
        self._dash_page.update_processes(procs)
        self._proc_page.update_processes(procs)

    @pyqtSlot(str)
    def _on_mode_changed(self, mode_str: str):
        self._dash_page.update_mode(mode_str)

        mode_lower = mode_str.lower()
        if "emergency" in mode_lower or "critical" in mode_lower:
            color = "#FF5252"
            icon  = "🔴"
        elif "saver" in mode_lower or "warning" in mode_lower:
            color = "#FFB300"
            icon  = "🟡"
        else:
            color = "#00E676"
            icon  = "●"

        self._sidebar_mode_lbl.setText(f"{icon} {mode_str}")
        self._sidebar_mode_lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: bold;")

        # Tray notification
        if self._tray and "normal" not in mode_lower:
            self._tray.showMessage(
                "PowerGuard — Optimization Active",
                f"Switched to: {mode_str}",
                QSystemTrayIcon.MessageIcon.Warning,
                4000,
            )

    @pyqtSlot(str, str, int, str, float)
    def _on_opt_action(self, action: str, proc_name: str, pid: int, reason: str, battery: float):
        self._logs_page.add_live_log(action, proc_name, pid, reason, battery)
        self._dash_page.update_last_action(action, proc_name)

    # ── System Tray ────────────────────────────────────────────────────────

    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self._tray = None
            return

        icon_px = _make_icon_pixmap("⚡", "#4FC3F7", 64)
        self._tray = QSystemTrayIcon(QIcon(icon_px), parent=self)
        self._tray.setToolTip("PowerGuard OS Monitor")

        tray_menu = QMenu()
        show_act = QAction("Show PowerGuard", self)
        show_act.triggered.connect(self._restore_from_tray)
        quit_act = QAction("Quit", self)
        quit_act.triggered.connect(self._quit_app)

        tray_menu.addAction(show_act)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_act)

        self._tray.setContextMenu(tray_menu)
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._restore_from_tray()

    def _restore_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ── Window events ──────────────────────────────────────────────────────

    def closeEvent(self, event):
        minimize_to_tray = self._db.get_setting("minimize_to_tray", "true") == "true"
        if minimize_to_tray and self._tray and self._tray.isVisible():
            event.ignore()
            self.hide()
            self._tray.showMessage(
                "PowerGuard",
                "Application minimized to tray. Double-click to restore.",
                QSystemTrayIcon.MessageIcon.Information,
                2000,
            )
        else:
            self._quit_app()

    def _quit_app(self):
        logger.info("Application closing — stopping worker.")
        self._worker.stop()
        self._worker.wait(3000)
        if self._tray:
            self._tray.hide()
        QApplication.quit()
