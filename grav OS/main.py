"""
PowerGuard OS Monitor
=====================
Entry point for the application.

Usage:
    python main.py

Requirements:
    pip install PyQt6 psutil pyqtgraph
"""

import sys
import os

# Ensure project root is on the path so all imports resolve correctly
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QCoreApplication
from PyQt6.QtGui import QFont

from ui.main_window import MainWindow
from utils.logger import get_logger

logger = get_logger("main")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PowerGuard OS Monitor")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("PowerGuard")

    # Set default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    logger.info("=" * 60)
    logger.info("  PowerGuard OS Monitor — Starting up")
    logger.info("=" * 60)

    window = MainWindow()
    window.show()

    exit_code = app.exec()
    logger.info("Application exited cleanly.")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
