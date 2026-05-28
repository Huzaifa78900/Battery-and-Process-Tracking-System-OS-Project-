"""
PowerGuard OS Monitor - Background Worker Thread
Runs all monitoring in a separate thread to keep the GUI responsive.
"""

import time
from PyQt6.QtCore import QThread, pyqtSignal, QMutex

from monitoring.battery_monitor import BatteryMonitor, BatterySnapshot
from monitoring.system_monitor import SystemMonitor, SystemSnapshot
from monitoring.process_monitor import ProcessMonitor, ProcessInfo
from optimization.optimizer import OptimizationEngine, OptimizationMode
from database.db_manager import DatabaseManager
from utils.logger import get_logger
from utils.constants import REFRESH_INTERVAL

logger = get_logger(__name__)


class MonitorWorker(QThread):
    """
    Background thread that:
      • Collects battery, system, and process data every N seconds
      • Emits signals so the GUI can update safely
      • Runs the optimization engine
    """

    battery_updated  = pyqtSignal(object)   # BatterySnapshot
    system_updated   = pyqtSignal(object)   # SystemSnapshot
    processes_updated = pyqtSignal(list)    # List[ProcessInfo]
    mode_changed     = pyqtSignal(str)      # OptimizationMode.value
    opt_action       = pyqtSignal(str, str, int, str, float)  # action, name, pid, reason, battery

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self._db = db
        self._running = True
        self._mutex = QMutex()
        self._refresh = int(db.get_setting("refresh_interval", REFRESH_INTERVAL))
        self._auto_optimize = db.get_setting("auto_optimize", "true") == "true"

        self._battery_mon = BatteryMonitor()
        self._system_mon  = SystemMonitor()
        self._proc_mon    = ProcessMonitor()
        self._optimizer   = OptimizationEngine(db, self._on_opt_action)

        self._last_mode = OptimizationMode.NORMAL
        self._snapshot_counter = 0

    def _on_opt_action(self, action, proc_name, pid, reason, battery):
        self.opt_action.emit(action, proc_name, pid, reason, battery)

    def stop(self):
        self._mutex.lock()
        self._running = False
        self._mutex.unlock()

    def run(self):
        """Main monitoring loop."""
        logger.info("Monitor worker started.")
        while True:
            self._mutex.lock()
            running = self._running
            self._mutex.unlock()
            if not running:
                break

            try:
                # Battery
                bat = self._battery_mon.get_snapshot()
                if bat:
                    self.battery_updated.emit(bat)

                    # Save battery history every ~30 s
                    self._snapshot_counter += 1
                    if self._snapshot_counter >= max(1, 30 // self._refresh):
                        self._snapshot_counter = 0
                        self._db.add_battery_snapshot(
                            bat.percentage, bat.is_charging, bat.discharge_rate
                        )

                # System (CPU / RAM)
                sys_snap = self._system_mon.get_snapshot()
                self.system_updated.emit(sys_snap)

                # Processes
                procs = self._proc_mon.get_processes()
                self.processes_updated.emit(procs)

                # Optimization
                if self._auto_optimize and bat:
                    mode, actions = self._optimizer.evaluate(bat.percentage, procs)
                    if mode != self._last_mode:
                        self._last_mode = mode
                        self.mode_changed.emit(mode.value)

            except Exception as e:
                logger.error(f"Worker loop error: {e}")

            time.sleep(self._refresh)

        logger.info("Monitor worker stopped.")
