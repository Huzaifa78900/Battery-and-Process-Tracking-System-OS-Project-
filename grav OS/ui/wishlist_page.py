"""
PowerGuard OS Monitor - Wishlist / Protected Applications Page
Allows users to manage which processes are always protected from optimization.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QMessageBox, QFrame, QInputDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush, QFont

from ui.widgets import SectionHeader, make_card
from database.db_manager import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)

# Built-in always-protected processes (cannot be removed by user)
ALWAYS_PROTECTED = {
    "explorer.exe", "svchost.exe", "csrss.exe",
    "winlogon.exe", "lsass.exe", "system",
}

EXAMPLE_APPS = [
    ("code.exe",        "Visual Studio Code"),
    ("chrome.exe",      "Google Chrome"),
    ("discord.exe",     "Discord"),
    ("steam.exe",       "Steam"),
    ("spotify.exe",     "Spotify"),
    ("notepad++.exe",   "Notepad++"),
    ("obs64.exe",       "OBS Studio"),
    ("slack.exe",       "Slack"),
]


class WishlistPage(QWidget):
    """Manage protected (wishlist) processes that are never auto-optimized."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Header
        hdr = QHBoxLayout()
        hdr.addWidget(SectionHeader("Protected Applications"))
        hdr.addStretch()
        root.addLayout(hdr)

        # Info strip
        info = QLabel(
            "🛡  Applications added here will NEVER be suspended or killed by the "
            "automatic optimization engine, regardless of battery level."
        )
        info.setObjectName("subValue")
        info.setWordWrap(True)
        info.setStyleSheet(
            "background-color: #0A1E2A; border: 1px solid #1565C0; border-radius: 8px;"
            "padding: 10px 14px; color: #4FC3F7; font-size: 12px;"
        )
        root.addWidget(info)

        # Main content: list + sidebar
        content = QHBoxLayout()
        content.setSpacing(16)

        # ── Left: current wishlist ──────────────────────────────────────
        left_card = make_card()
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(16, 14, 16, 14)
        left_layout.setSpacing(10)

        left_title = QLabel("Protected Processes")
        left_title.setObjectName("cardTitle")
        left_layout.addWidget(left_title)

        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Filter list…")
        self._search.textChanged.connect(self._filter_list)
        left_layout.addWidget(self._search)

        self._list = QListWidget()
        self._list.setStyleSheet("""
            QListWidget {
                background-color: #151820;
                border: none;
                border-radius: 8px;
            }
            QListWidget::item {
                padding: 10px 14px;
                border-bottom: 1px solid #1C2030;
                color: #E8EAF0;
            }
            QListWidget::item:selected {
                background-color: #252A3A;
                color: #4FC3F7;
            }
        """)
        left_layout.addWidget(self._list)

        # Buttons
        btn_row = QHBoxLayout()

        self._add_btn = QPushButton("＋  Add Process")
        self._add_btn.setObjectName("primaryBtn")
        self._add_btn.clicked.connect(self._add_custom)
        btn_row.addWidget(self._add_btn)

        self._remove_btn = QPushButton("🗑  Remove")
        self._remove_btn.setObjectName("dangerBtn")
        self._remove_btn.clicked.connect(self._remove_selected)
        btn_row.addWidget(self._remove_btn)

        left_layout.addLayout(btn_row)
        content.addWidget(left_card, stretch=3)

        # ── Right: quick-add suggestions ───────────────────────────────
        right_card = make_card()
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(16, 14, 16, 14)
        right_layout.setSpacing(10)

        right_title = QLabel("Quick Add Popular Apps")
        right_title.setObjectName("cardTitle")
        right_layout.addWidget(right_title)

        right_sub = QLabel("Click to instantly protect a popular application:")
        right_sub.setObjectName("subValue")
        right_sub.setWordWrap(True)
        right_layout.addWidget(right_sub)

        for exe, display_name in EXAMPLE_APPS:
            btn = QPushButton(f"  {display_name}  ({exe})")
            btn.setObjectName("secondaryBtn")
            btn.setProperty("exe", exe)
            btn.setProperty("display", display_name)
            btn.clicked.connect(self._quick_add)
            right_layout.addWidget(btn)

        right_layout.addStretch()

        # Tips
        tips_lbl = QLabel(
            "💡 Tips:\n"
            "• Use the exact .exe process name\n"
            "• System processes are always protected\n"
            "• Changes are saved automatically"
        )
        tips_lbl.setObjectName("subValue")
        tips_lbl.setWordWrap(True)
        tips_lbl.setStyleSheet(
            "background-color: #1C2030; border-radius: 8px; "
            "padding: 10px 12px; color: #9CA3AF; font-size: 11px;"
        )
        right_layout.addWidget(tips_lbl)

        content.addWidget(right_card, stretch=2)
        root.addLayout(content)

    # ── List management ────────────────────────────────────────────────────

    def _refresh_list(self):
        """Reload wishlist from database."""
        self._list.clear()
        entries = self._db.get_wishlist()
        for entry in entries:
            name = entry["process_name"]
            desc = entry.get("description", "")
            item = QListWidgetItem()
            is_builtin = name.lower() in ALWAYS_PROTECTED

            display = f"{'🔒 ' if is_builtin else '🛡 '}{name}"
            if desc:
                display += f"   —   {desc}"
            item.setText(display)
            item.setData(Qt.ItemDataRole.UserRole, name)

            if is_builtin:
                item.setForeground(QBrush(QColor("#4FC3F7")))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            else:
                item.setForeground(QBrush(QColor("#E8EAF0")))

            self._list.addItem(item)

    def _filter_list(self, text: str):
        for i in range(self._list.count()):
            item = self._list.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    def _add_custom(self):
        name, ok = QInputDialog.getText(
            self, "Add Process",
            "Enter the exact process name (e.g. chrome.exe):"
        )
        if ok and name.strip():
            name = name.strip()
            ok2 = self._db.add_to_wishlist(name, "User-added")
            if ok2:
                self._refresh_list()
                logger.info(f"Wishlist: added {name}")
            else:
                QMessageBox.warning(self, "Already Protected", f"'{name}' is already in the list.")

    def _quick_add(self):
        sender = self.sender()
        exe = sender.property("exe")
        disp = sender.property("display")
        ok = self._db.add_to_wishlist(exe, disp)
        if ok:
            self._refresh_list()
        else:
            QMessageBox.information(self, "Already Added", f"'{exe}' is already protected.")

    def _remove_selected(self):
        item = self._list.currentItem()
        if not item:
            QMessageBox.information(self, "No Selection", "Please select a process to remove.")
            return

        name = item.data(Qt.ItemDataRole.UserRole)
        if name and name.lower() in ALWAYS_PROTECTED:
            QMessageBox.warning(
                self, "Cannot Remove",
                f"'{name}' is a built-in critical system process and cannot be removed from protection."
            )
            return

        reply = QMessageBox.question(
            self, "Remove Protection",
            f"Remove '{name}' from the protected list?\n\n"
            "This process may be automatically optimized when battery is low.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._db.remove_from_wishlist(name)
            self._refresh_list()
            logger.info(f"Wishlist: removed {name}")

    def refresh(self):
        """Public method to refresh data when tab becomes active."""
        self._refresh_list()
