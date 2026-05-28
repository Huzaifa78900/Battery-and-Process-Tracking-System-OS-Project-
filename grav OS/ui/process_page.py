"""
PowerGuard OS Monitor - Process Manager Page
Shows all running processes in a live table with right-click actions.
"""

import psutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QPushButton, QHeaderView, QMenu, QMessageBox,
    QAbstractItemView, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QBrush

from ui.widgets import SectionHeader, make_card
from monitoring.process_monitor import ProcessMonitor, ProcessInfo
from database.db_manager import DatabaseManager
from utils.constants import (
    CRITICAL_SYSTEM_PROCESSES, COLOR_ACCENT_RED, COLOR_ACCENT_AMBER, COLOR_ACCENT_BLUE
)
from utils.logger import get_logger

logger = get_logger(__name__)

# Column indices
COL_NAME   = 0
COL_PID    = 1
COL_CPU    = 2
COL_MEM    = 3
COL_STATUS = 4
COL_PRIO   = 5


class ProcessPage(QWidget):
    """Full process manager with search, sort, and right-click actions."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        self._proc_mon = ProcessMonitor()
        self._all_procs: list[ProcessInfo] = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        hdr.addWidget(SectionHeader("Process Manager"))
        hdr.addStretch()

        self._count_lbl = QLabel("0 processes")
        self._count_lbl.setObjectName("subValue")
        hdr.addWidget(self._count_lbl)
        root.addLayout(hdr)

        # Search + sort bar
        bar = QHBoxLayout()
        bar.setSpacing(10)

        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Search by name or PID…")
        self._search.textChanged.connect(self._apply_filter)
        bar.addWidget(self._search, stretch=3)

        self._sort_cb = QComboBox()
        self._sort_cb.addItems(["Sort: CPU ▼", "Sort: Memory ▼", "Sort: Name ▲", "Sort: PID ▲"])
        self._sort_cb.currentIndexChanged.connect(self._apply_filter)
        bar.addWidget(self._sort_cb)

        self._refresh_btn = QPushButton("↺  Refresh")
        self._refresh_btn.setObjectName("secondaryBtn")
        self._refresh_btn.clicked.connect(self._manual_refresh)
        bar.addWidget(self._refresh_btn)

        root.addLayout(bar)

        # Table
        self._table = QTableWidget(0, 6)
        self._table.setObjectName("processTable")
        self._table.setHorizontalHeaderLabels(
            ["Process Name", "PID", "CPU %", "Memory (MB)", "Status", "Priority"]
        )
        self._table.horizontalHeader().setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Stretch)
        for col in (COL_PID, COL_CPU, COL_MEM, COL_STATUS, COL_PRIO):
            self._table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.Interactive
            )
        self._table.horizontalHeader().setMinimumSectionSize(80)

        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._show_context_menu)
        self._table.setSortingEnabled(False)  # we sort manually
        self._table.verticalHeader().hide()

        root.addWidget(self._table)

        # Legend
        legend = QHBoxLayout()
        for color, text in [
            ("#FF5252", "High CPU  "),
            ("#FFB300", "High Memory  "),
            ("#4FC3F7", "Protected / Critical"),
        ]:
            dot = QLabel(f"<span style='color:{color}'>■</span>  {text}")
            dot.setObjectName("subValue")
            legend.addWidget(dot)
        legend.addStretch()
        root.addLayout(legend)

    # ── Data update ────────────────────────────────────────────────────────

    def update_processes(self, procs: list[ProcessInfo]):
        self._all_procs = procs
        self._apply_filter()

    def _apply_filter(self):
        query = self._search.text().strip().lower()
        sort_idx = self._sort_cb.currentIndex()

        procs = self._all_procs

        # Filter
        if query:
            procs = [p for p in procs
                     if query in p.name.lower() or query in str(p.pid)]

        # Sort
        if sort_idx == 0:
            procs = sorted(procs, key=lambda p: p.cpu_percent, reverse=True)
        elif sort_idx == 1:
            procs = sorted(procs, key=lambda p: p.memory_mb, reverse=True)
        elif sort_idx == 2:
            procs = sorted(procs, key=lambda p: p.name.lower())
        else:
            procs = sorted(procs, key=lambda p: p.pid)

        self._populate_table(procs)
        self._count_lbl.setText(f"{len(procs)} processes")

    def _populate_table(self, procs: list[ProcessInfo]):
        self._table.blockSignals(True)
        self._table.setRowCount(0)
        self._table.setRowCount(len(procs))
        
        # Cache wishlist for this refresh to avoid 300+ database connections in the GUI thread
        wishlist_names = {entry["process_name"].lower() for entry in self._db.get_wishlist()}
        
        for row, p in enumerate(procs):
            items = [
                QTableWidgetItem(p.name),
                QTableWidgetItem(str(p.pid)),
                QTableWidgetItem(f"{p.cpu_percent:.1f}"),
                QTableWidgetItem(f"{p.memory_mb:.1f}"),
                QTableWidgetItem(p.status),
                QTableWidgetItem(p.priority),
            ]
            # Right-align numeric columns
            for col in (COL_PID, COL_CPU, COL_MEM):
                items[col].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            # Store PID in UserRole on name column
            items[COL_NAME].setData(Qt.ItemDataRole.UserRole, p.pid)
            items[COL_NAME].setData(Qt.ItemDataRole.UserRole + 1, p.name)

            # Row coloring
            is_wished = p.name.lower() in wishlist_names
            if p.is_critical or is_wished:
                row_color = QColor("#0A1E2A")
                text_color = QColor(COLOR_ACCENT_BLUE)
            elif p.is_high_cpu:
                row_color = QColor("#2A0A0A")
                text_color = QColor(COLOR_ACCENT_RED)
            elif p.is_high_mem:
                row_color = QColor("#2A1E00")
                text_color = QColor(COLOR_ACCENT_AMBER)
            else:
                row_color = None
                text_color = QColor("#E8EAF0")

            for col, item in enumerate(items):
                item.setForeground(QBrush(text_color))
                if row_color:
                    item.setBackground(QBrush(row_color))
                self._table.setItem(row, col, item)

        self._table.resizeColumnsToContents()
        self._table.blockSignals(False)

    # ── Context menu ───────────────────────────────────────────────────────

    def _get_selected_proc(self):
        row = self._table.currentRow()
        if row < 0:
            return None, None
        name_item = self._table.item(row, COL_NAME)
        if not name_item:
            return None, None
        pid  = name_item.data(Qt.ItemDataRole.UserRole)
        name = name_item.data(Qt.ItemDataRole.UserRole + 1)
        return pid, name

    def _show_context_menu(self, pos):
        pid, name = self._get_selected_proc()
        if pid is None:
            return

        is_protected = (
            name.lower() in CRITICAL_SYSTEM_PROCESSES or
            self._db.is_in_wishlist(name)
        )

        menu = QMenu(self)

        end_act      = menu.addAction("🔴  End Process")
        suspend_act  = menu.addAction("⏸  Suspend Process")
        resume_act   = menu.addAction("▶  Resume Process")
        menu.addSeparator()
        prio_menu    = menu.addMenu("⚡  Change Priority")
        prio_high    = prio_menu.addAction("High")
        prio_normal  = prio_menu.addAction("Normal")
        prio_low     = prio_menu.addAction("Low / Idle")
        menu.addSeparator()
        protect_act  = menu.addAction("🛡  Add to Wishlist")
        remove_act   = menu.addAction("❌  Remove from Wishlist")

        if is_protected:
            end_act.setEnabled(False)
            suspend_act.setEnabled(False)

        action = menu.exec(self._table.viewport().mapToGlobal(pos))

        if action == end_act:
            self._confirm_kill(pid, name)
        elif action == suspend_act:
            self._do_suspend(pid, name)
        elif action == resume_act:
            self._do_resume(pid, name)
        elif action == prio_high:
            self._set_prio(pid, name, psutil.HIGH_PRIORITY_CLASS if hasattr(psutil, "HIGH_PRIORITY_CLASS") else -10)
        elif action == prio_normal:
            self._set_prio(pid, name, psutil.NORMAL_PRIORITY_CLASS if hasattr(psutil, "NORMAL_PRIORITY_CLASS") else 0)
        elif action == prio_low:
            self._set_prio(pid, name, psutil.IDLE_PRIORITY_CLASS if hasattr(psutil, "IDLE_PRIORITY_CLASS") else 19)
        elif action == protect_act:
            self._db.add_to_wishlist(name, "User-added")
            self._info(f"'{name}' added to Wishlist.")
        elif action == remove_act:
            self._db.remove_from_wishlist(name)
            self._info(f"'{name}' removed from Wishlist.")

    def _confirm_kill(self, pid: int, name: str):
        reply = QMessageBox.question(
            self, "Confirm End Process",
            f"Are you sure you want to terminate '{name}' (PID {pid})?\n\n"
            "Unsaved work in that application will be lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            ok = ProcessMonitor.kill_process(pid)
            if ok:
                self._info(f"Process '{name}' terminated.")
            else:
                self._warn(f"Could not terminate '{name}'. It may be protected.")

    def _do_suspend(self, pid, name):
        ok = ProcessMonitor.suspend_process(pid)
        self._info(f"'{name}' suspended." if ok else f"Could not suspend '{name}'.")

    def _do_resume(self, pid, name):
        ok = ProcessMonitor.resume_process(pid)
        self._info(f"'{name}' resumed." if ok else f"Could not resume '{name}'.")

    def _set_prio(self, pid, name, prio):
        ok = ProcessMonitor.set_priority(pid, prio)
        self._info(f"Priority changed for '{name}'." if ok else f"Could not change priority for '{name}'.")

    def _manual_refresh(self):
        procs = self._proc_mon.get_processes()
        self.update_processes(procs)

    def _info(self, msg: str):
        QMessageBox.information(self, "PowerGuard", msg)

    def _warn(self, msg: str):
        QMessageBox.warning(self, "PowerGuard", msg)
