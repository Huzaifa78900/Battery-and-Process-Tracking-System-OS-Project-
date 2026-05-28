"""
PowerGuard OS Monitor - Logs Page
Displays optimization history, battery warnings, and suspended/killed processes.
"""

import csv
import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QFileDialog, QAbstractItemView, QLineEdit,
    QComboBox, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush

from ui.widgets import SectionHeader, make_card
from database.db_manager import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)

ACTION_COLORS = {
    "SUSPENDED":       ("#FFB300", "#2A1E00"),
    "RESUMED":         ("#00E676", "#0A2A1A"),
    "PRIORITY_REDUCED":("#4FC3F7", "#0A1E2A"),
    "KILLED":          ("#FF5252", "#2A0A0A"),
}

COL_TIME   = 0
COL_ACTION = 1
COL_PROC   = 2
COL_PID    = 3
COL_REASON = 4
COL_BATT   = 5


class LogsPage(QWidget):
    """View and export optimization logs."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        self._all_logs: list[dict] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        hdr.addWidget(SectionHeader("Optimization Logs"))
        hdr.addStretch()
        self._count_lbl = QLabel("0 entries")
        self._count_lbl.setObjectName("subValue")
        hdr.addWidget(self._count_lbl)
        root.addLayout(hdr)

        # Toolbar
        bar = QHBoxLayout()
        bar.setSpacing(10)

        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Search logs…")
        self._search.textChanged.connect(self._apply_filter)
        bar.addWidget(self._search, stretch=3)

        self._action_cb = QComboBox()
        self._action_cb.addItems(["All Actions", "SUSPENDED", "RESUMED", "PRIORITY_REDUCED", "KILLED"])
        self._action_cb.currentIndexChanged.connect(self._apply_filter)
        bar.addWidget(self._action_cb)

        self._refresh_btn = QPushButton("↺  Refresh")
        self._refresh_btn.setObjectName("secondaryBtn")
        self._refresh_btn.clicked.connect(self.refresh)
        bar.addWidget(self._refresh_btn)

        self._export_btn = QPushButton("📤  Export CSV")
        self._export_btn.setObjectName("primaryBtn")
        self._export_btn.clicked.connect(self._export_csv)
        bar.addWidget(self._export_btn)

        self._clear_btn = QPushButton("🗑  Clear Logs")
        self._clear_btn.setObjectName("dangerBtn")
        self._clear_btn.clicked.connect(self._clear_logs)
        bar.addWidget(self._clear_btn)

        root.addLayout(bar)

        # Table
        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(
            ["Timestamp", "Action", "Process", "PID", "Reason", "Battery %"]
        )
        self._table.horizontalHeader().setSectionResizeMode(COL_REASON, QHeaderView.ResizeMode.Stretch)
        for col in (COL_TIME, COL_ACTION, COL_PROC, COL_PID, COL_BATT):
            self._table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().hide()
        root.addWidget(self._table)

        # Stats strip
        self._stats_card = make_card()
        stats_layout = QHBoxLayout(self._stats_card)
        stats_layout.setContentsMargins(16, 10, 16, 10)
        self._stat_labels: dict[str, QLabel] = {}
        for key, color in [
            ("SUSPENDED", "#FFB300"),
            ("RESUMED",   "#00E676"),
            ("PRIORITY_REDUCED", "#4FC3F7"),
            ("KILLED",    "#FF5252"),
        ]:
            lbl = QLabel(f"{key}: 0")
            lbl.setStyleSheet(f"color: {color}; font-size: 12px;")
            self._stat_labels[key] = lbl
            stats_layout.addWidget(lbl)
        stats_layout.addStretch()
        root.addWidget(self._stats_card)

    # ── Data ──────────────────────────────────────────────────────────────

    def refresh(self):
        """Reload logs from database."""
        self._all_logs = self._db.get_logs(200)
        self._apply_filter()
        self._update_stats()

    def _apply_filter(self):
        query = self._search.text().strip().lower()
        action_filter = self._action_cb.currentText()

        logs = self._all_logs
        if action_filter != "All Actions":
            logs = [l for l in logs if l.get("action") == action_filter]
        if query:
            logs = [l for l in logs if
                    query in (l.get("process_name") or "").lower() or
                    query in (l.get("reason") or "").lower() or
                    query in str(l.get("pid") or "")]

        self._populate_table(logs)
        self._count_lbl.setText(f"{len(logs)} entries")

    def _populate_table(self, logs: list[dict]):
        self._table.setRowCount(len(logs))
        for row, log in enumerate(logs):
            action = log.get("action", "")
            fg_color, bg_color = ACTION_COLORS.get(action, ("#E8EAF0", "#1C2030"))

            ts = log.get("timestamp", "")
            # Trim microseconds if present
            if "." in str(ts):
                ts = str(ts).split(".")[0]

            bat = log.get("battery_level")
            bat_str = f"{bat:.1f}%" if bat is not None else "--"

            cells = [
                ts,
                action,
                log.get("process_name") or "--",
                str(log.get("pid") or "--"),
                log.get("reason") or "--",
                bat_str,
            ]

            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setForeground(QBrush(QColor(fg_color)))
                if col == COL_ACTION:
                    item.setBackground(QBrush(QColor(bg_color)))
                self._table.setItem(row, col, item)

    def _update_stats(self):
        from collections import Counter
        counts = Counter(l.get("action") for l in self._all_logs)
        for key, lbl in self._stat_labels.items():
            c = counts.get(key, 0)
            lbl.setText(f"{key}: {c}")

    # ── Actions ────────────────────────────────────────────────────────────

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Logs", "powerguard_logs.csv", "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f, fieldnames=["timestamp", "action", "process_name", "pid", "reason", "battery_level"]
                )
                writer.writeheader()
                writer.writerows(self._all_logs)
            QMessageBox.information(self, "Export Complete", f"Logs exported to:\n{path}")
            logger.info(f"Logs exported to {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))

    def _clear_logs(self):
        reply = QMessageBox.question(
            self, "Clear Logs",
            "Are you sure you want to clear all optimization logs?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            with self._db._get_connection() as conn:
                conn.execute("DELETE FROM optimization_logs")
                conn.commit()
            self._all_logs = []
            self._apply_filter()
            self._update_stats()
            logger.info("Optimization logs cleared by user.")

    def add_live_log(self, action: str, proc_name: str, pid: int, reason: str, battery: float):
        """Called by the worker when a real-time optimization action occurs."""
        entry = {
            "timestamp":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action":       action,
            "process_name": proc_name,
            "pid":          pid,
            "reason":       reason,
            "battery_level": battery,
        }
        self._all_logs.insert(0, entry)
        self._apply_filter()
        self._update_stats()
