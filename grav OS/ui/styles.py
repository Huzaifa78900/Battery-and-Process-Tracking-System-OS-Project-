"""
PowerGuard OS Monitor - Stylesheet
Dark glassmorphism theme.
"""

MAIN_STYLESHEET = """
/* ── Global ────────────────────────────────────────────────────────── */
* {
    font-family: 'Segoe UI', 'Consolas', monospace;
    color: #E8EAF0;
}

QMainWindow, QWidget#centralWidget {
    background-color: #0D0F14;
}

QWidget {
    background-color: transparent;
    font-size: 13px;
}

/* ── Sidebar ───────────────────────────────────────────────────────── */
QWidget#sidebar {
    background-color: #111318;
    border-right: 1px solid #252A3A;
    min-width: 200px;
    max-width: 200px;
}

QPushButton#navBtn {
    background-color: transparent;
    border: none;
    border-radius: 8px;
    padding: 10px 16px;
    text-align: left;
    font-size: 13px;
    color: #6B7280;
    margin: 2px 8px;
}

QPushButton#navBtn:hover {
    background-color: #1C2030;
    color: #E8EAF0;
}

QPushButton#navBtn:checked {
    background-color: #1C2030;
    color: #4FC3F7;
    border-left: 3px solid #4FC3F7;
}

/* ── Card panels ───────────────────────────────────────────────────── */
QFrame#card {
    background-color: #1C2030;
    border: 1px solid #252A3A;
    border-radius: 12px;
    padding: 4px;
}

/* ── Labels ────────────────────────────────────────────────────────── */
QLabel#sectionTitle {
    font-size: 18px;
    font-weight: bold;
    color: #E8EAF0;
}

QLabel#cardTitle {
    font-size: 11px;
    color: #6B7280;
    text-transform: uppercase;
    letter-spacing: 1px;
}

QLabel#bigValue {
    font-size: 28px;
    font-weight: bold;
    color: #4FC3F7;
}

QLabel#subValue {
    font-size: 12px;
    color: #9CA3AF;
}

QLabel#statusBadge {
    font-size: 11px;
    font-weight: bold;
    border-radius: 8px;
    padding: 3px 10px;
}

/* ── Progress Bars ─────────────────────────────────────────────────── */
QProgressBar {
    background-color: #252A3A;
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    border-radius: 5px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #4FC3F7, stop:1 #00E676);
}

QProgressBar#battery::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #00E676, stop:1 #69F0AE);
}

QProgressBar#battery_warning::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFB300, stop:1 #FF6F00);
}

QProgressBar#battery_critical::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FF5252, stop:1 #D50000);
}

/* ── Table ─────────────────────────────────────────────────────────── */
QTableWidget {
    background-color: #151820;
    gridline-color: #1C2030;
    border: none;
    border-radius: 8px;
    selection-background-color: #252A3A;
    alternate-background-color: #161A24;
}

QTableWidget::item {
    padding: 6px 10px;
    border: none;
    color: #E8EAF0;
}

QTableWidget::item:selected {
    background-color: #252A3A;
    color: #4FC3F7;
}

QHeaderView::section {
    background-color: #1C2030;
    border: none;
    border-bottom: 1px solid #252A3A;
    padding: 8px 10px;
    font-size: 11px;
    font-weight: bold;
    color: #6B7280;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ── Input / Search ────────────────────────────────────────────────── */
QLineEdit {
    background-color: #1C2030;
    border: 1px solid #252A3A;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #E8EAF0;
    selection-background-color: #4FC3F7;
}

QLineEdit:focus {
    border-color: #4FC3F7;
}

QLineEdit::placeholder {
    color: #6B7280;
}

/* ── Buttons ───────────────────────────────────────────────────────── */
QPushButton#primaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1565C0, stop:1 #0288D1);
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: bold;
    color: #FFFFFF;
}

QPushButton#primaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1976D2, stop:1 #039BE5);
}

QPushButton#primaryBtn:pressed {
    background-color: #0D47A1;
}

QPushButton#dangerBtn {
    background-color: #B71C1C;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: bold;
    color: #FFFFFF;
}

QPushButton#dangerBtn:hover {
    background-color: #C62828;
}

QPushButton#secondaryBtn {
    background-color: #252A3A;
    border: 1px solid #323847;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13px;
    color: #E8EAF0;
}

QPushButton#secondaryBtn:hover {
    background-color: #2E3448;
    border-color: #4FC3F7;
}

/* ── Scrollbar ─────────────────────────────────────────────────────── */
QScrollBar:vertical {
    width: 6px;
    background: #111318;
    border-radius: 3px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #252A3A;
    border-radius: 3px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background: #4FC3F7;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    height: 6px;
    background: #111318;
    border-radius: 3px;
}

QScrollBar::handle:horizontal {
    background: #252A3A;
    border-radius: 3px;
}

/* ── Context menu ──────────────────────────────────────────────────── */
QMenu {
    background-color: #1C2030;
    border: 1px solid #252A3A;
    border-radius: 8px;
    padding: 4px;
}

QMenu::item {
    padding: 8px 20px;
    border-radius: 4px;
    color: #E8EAF0;
}

QMenu::item:selected {
    background-color: #252A3A;
    color: #4FC3F7;
}

QMenu::separator {
    height: 1px;
    background: #252A3A;
    margin: 4px 0;
}

/* ── Tooltip ───────────────────────────────────────────────────────── */
QToolTip {
    background-color: #1C2030;
    border: 1px solid #4FC3F7;
    border-radius: 6px;
    color: #E8EAF0;
    padding: 4px 8px;
}

/* ── Tab / Combobox ────────────────────────────────────────────────── */
QComboBox {
    background-color: #1C2030;
    border: 1px solid #252A3A;
    border-radius: 8px;
    padding: 6px 12px;
    color: #E8EAF0;
    min-width: 120px;
}

QComboBox::drop-down {
    border: none;
}

QComboBox QAbstractItemView {
    background-color: #1C2030;
    border: 1px solid #252A3A;
    selection-background-color: #252A3A;
    color: #E8EAF0;
}

/* ── Splitter ──────────────────────────────────────────────────────── */
QSplitter::handle {
    background-color: #252A3A;
    width: 1px;
}
"""
