"""
PowerGuard OS Monitor - Settings Page
User preferences: refresh rate, thresholds, auto-optimize toggle, tray, etc.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QSlider, QSpinBox, QGroupBox, QFormLayout,
    QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal

from ui.widgets import SectionHeader, make_card
from database.db_manager import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)


class SettingsPage(QWidget):
    """Application settings with live save to SQLite."""

    settings_changed = pyqtSignal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        self._build_ui()
        self._load_settings()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)
        root.addWidget(SectionHeader("Settings"))

        # ── Monitoring ─────────────────────────────────────────────────
        mon_card = self._make_group("⚙  Monitoring")
        mon_form = QFormLayout()
        mon_form.setSpacing(14)
        mon_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._refresh_spin = QSpinBox()
        self._refresh_spin.setRange(1, 30)
        self._refresh_spin.setSuffix(" seconds")
        self._refresh_spin.setFixedWidth(130)
        mon_form.addRow("Refresh interval:", self._refresh_spin)

        self._auto_opt_cb = QCheckBox("Automatically optimize processes based on battery level")
        mon_form.addRow("Auto-optimize:", self._auto_opt_cb)

        self._notify_cb = QCheckBox("Show system notifications for battery warnings")
        mon_form.addRow("Notifications:", self._notify_cb)

        mon_card.layout().addLayout(mon_form)
        root.addWidget(mon_card)

        # ── Battery thresholds ─────────────────────────────────────────
        bat_card = self._make_group("🔋  Battery Thresholds")
        bat_form = QFormLayout()
        bat_form.setSpacing(14)
        bat_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._warn_spin = QSpinBox()
        self._warn_spin.setRange(10, 60)
        self._warn_spin.setSuffix("  %  (Warning mode triggers below this)")
        self._warn_spin.setFixedWidth(280)
        bat_form.addRow("Warning threshold:", self._warn_spin)

        self._crit_spin = QSpinBox()
        self._crit_spin.setRange(5, 30)
        self._crit_spin.setSuffix("  %  (Critical mode triggers below this)")
        self._crit_spin.setFixedWidth(280)
        bat_form.addRow("Critical threshold:", self._crit_spin)

        bat_card.layout().addLayout(bat_form)
        root.addWidget(bat_card)

        # ── System tray ────────────────────────────────────────────────
        tray_card = self._make_group("🖥  System Tray")
        tray_form = QFormLayout()
        tray_form.setSpacing(14)
        tray_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._tray_cb = QCheckBox("Minimize to system tray instead of taskbar")
        tray_form.addRow("Tray minimize:", self._tray_cb)

        tray_card.layout().addLayout(tray_form)
        root.addWidget(tray_card)

        # ── Save button ────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        reset_btn = QPushButton("↺  Reset to Defaults")
        reset_btn.setObjectName("secondaryBtn")
        reset_btn.clicked.connect(self._reset_defaults)
        btn_row.addWidget(reset_btn)

        save_btn = QPushButton("💾  Save Settings")
        save_btn.setObjectName("primaryBtn")
        save_btn.clicked.connect(self._save_settings)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)
        root.addStretch()

        # ── About ──────────────────────────────────────────────────────
        about_card = self._make_group("ℹ  About PowerGuard OS Monitor")
        about_lbl = QLabel(
            "<b>PowerGuard OS Monitor v1.0.0</b><br>"
            "Intelligent battery optimization and system monitoring tool.<br><br>"
            "Built with Python · PyQt6 · psutil · pyqtgraph · SQLite<br>"
            "© 2024 PowerGuard Team"
        )
        about_lbl.setObjectName("subValue")
        about_lbl.setWordWrap(True)
        about_card.layout().addWidget(about_lbl)
        root.addWidget(about_card)

    def _make_group(self, title: str) -> QWidget:
        """Create a styled group card widget."""
        card = make_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)

        lbl = QLabel(title)
        lbl.setObjectName("cardTitle")
        lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #E8EAF0; margin-bottom: 4px;")
        layout.addWidget(lbl)

        return card

    def _load_settings(self):
        self._refresh_spin.setValue(int(self._db.get_setting("refresh_interval", "3")))
        self._auto_opt_cb.setChecked(self._db.get_setting("auto_optimize", "true") == "true")
        self._notify_cb.setChecked(self._db.get_setting("notify_battery_low", "true") == "true")
        self._warn_spin.setValue(int(self._db.get_setting("battery_warning_threshold", "30")))
        self._crit_spin.setValue(int(self._db.get_setting("battery_critical_threshold", "15")))
        self._tray_cb.setChecked(self._db.get_setting("minimize_to_tray", "true") == "true")

    def _save_settings(self):
        # Validate thresholds
        warn = self._warn_spin.value()
        crit = self._crit_spin.value()
        if crit >= warn:
            QMessageBox.warning(
                self, "Invalid Thresholds",
                "The Critical threshold must be LOWER than the Warning threshold."
            )
            return

        self._db.set_setting("refresh_interval", str(self._refresh_spin.value()))
        self._db.set_setting("auto_optimize", "true" if self._auto_opt_cb.isChecked() else "false")
        self._db.set_setting("notify_battery_low", "true" if self._notify_cb.isChecked() else "false")
        self._db.set_setting("battery_warning_threshold", str(warn))
        self._db.set_setting("battery_critical_threshold", str(crit))
        self._db.set_setting("minimize_to_tray", "true" if self._tray_cb.isChecked() else "false")

        logger.info("Settings saved.")
        self.settings_changed.emit()
        QMessageBox.information(
            self, "Settings Saved",
            "Settings have been saved.\nSome changes (refresh interval) take effect on next restart."
        )

    def _reset_defaults(self):
        reply = QMessageBox.question(
            self, "Reset Settings",
            "Reset all settings to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._refresh_spin.setValue(3)
            self._auto_opt_cb.setChecked(True)
            self._notify_cb.setChecked(True)
            self._warn_spin.setValue(30)
            self._crit_spin.setValue(15)
            self._tray_cb.setChecked(True)
            self._save_settings()
