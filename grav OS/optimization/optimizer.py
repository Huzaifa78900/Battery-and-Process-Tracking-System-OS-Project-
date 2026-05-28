"""
PowerGuard OS Monitor - Smart Optimization Engine
Automatically manages processes based on battery level.
"""

import psutil
from enum import Enum
from typing import List, Callable, Optional
from monitoring.process_monitor import ProcessMonitor, ProcessInfo
from database.db_manager import DatabaseManager
from utils.constants import (
    BATTERY_WARNING, BATTERY_CRITICAL, CRITICAL_SYSTEM_PROCESSES, HIGH_CPU_THRESHOLD
)
from utils.logger import get_logger

logger = get_logger(__name__)


class OptimizationMode(Enum):
    NORMAL   = "Normal"
    WARNING  = "Power Saver"
    CRITICAL = "Emergency"


class OptimizationEngine:
    """
    Intelligent optimization engine.
    Applies process priority reduction / suspension based on battery level,
    while respecting the user-defined wishlist and critical system processes.
    """

    def __init__(self, db: DatabaseManager, log_callback: Optional[Callable] = None):
        self._db = db
        self._proc_monitor = ProcessMonitor()
        self._log_callback = log_callback  # called with (action, process_name, pid, reason)
        self._suspended_pids: set = set()
        self._mode = OptimizationMode.NORMAL

    @property
    def mode(self) -> OptimizationMode:
        return self._mode

    def _is_protected(self, name: str, wishlist: set) -> bool:
        """Return True if the process should never be touched."""
        n = name.lower()
        return n in CRITICAL_SYSTEM_PROCESSES or n in wishlist

    def _log(self, action: str, proc_name: str, pid: int, reason: str, battery: float):
        logger.info(f"[Optimizer] {action}: {proc_name} ({pid}) — {reason}")
        self._db.add_log(action, proc_name, pid, reason, battery)
        if self._log_callback:
            self._log_callback(action, proc_name, pid, reason, battery)

    def evaluate(self, battery_percent: float, processes: List[ProcessInfo]):
        """
        Main optimization routine — called on every monitor tick.
        Decides mode, then applies the appropriate actions.
        """
        old_mode = self._mode

        if battery_percent <= BATTERY_CRITICAL:
            self._mode = OptimizationMode.CRITICAL
        elif battery_percent <= BATTERY_WARNING:
            self._mode = OptimizationMode.WARNING
        else:
            self._mode = OptimizationMode.NORMAL
            self._restore_suspended(processes, battery_percent)
            return self._mode, []

        # Prefetch wishlist to avoid making repeated database connections in a loop
        wishlist = {entry["process_name"].lower() for entry in self._db.get_wishlist()}

        if self._mode == OptimizationMode.WARNING:
            actions = self._apply_warning_mode(processes, battery_percent, wishlist)
        else:
            actions = self._apply_critical_mode(processes, battery_percent, wishlist)

        return self._mode, actions

    def _apply_warning_mode(self, processes: List[ProcessInfo], battery: float, wishlist: set):
        """Reduce priority of high-CPU non-critical processes."""
        actions = []
        if not hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
            # Non-Windows fallback
            below_normal = 10
        else:
            below_normal = psutil.BELOW_NORMAL_PRIORITY_CLASS

        for proc in processes:
            if self._is_protected(proc.name, wishlist):
                continue
            if proc.cpu_percent > HIGH_CPU_THRESHOLD:
                ok = ProcessMonitor.set_priority(proc.pid, below_normal)
                if ok:
                    reason = f"Battery {battery:.0f}% — CPU usage {proc.cpu_percent:.1f}%"
                    self._log("PRIORITY_REDUCED", proc.name, proc.pid, reason, battery)
                    actions.append(("PRIORITY_REDUCED", proc.name, proc.pid))
        return actions

    def _apply_critical_mode(self, processes: List[ProcessInfo], battery: float, wishlist: set):
        """Suspend high-CPU non-critical background processes."""
        actions = []
        for proc in processes:
            if self._is_protected(proc.name, wishlist):
                continue
            if proc.cpu_percent > HIGH_CPU_THRESHOLD and proc.pid not in self._suspended_pids:
                ok = ProcessMonitor.suspend_process(proc.pid)
                if ok:
                    self._suspended_pids.add(proc.pid)
                    reason = f"Battery critical {battery:.0f}% — CPU {proc.cpu_percent:.1f}%"
                    self._log("SUSPENDED", proc.name, proc.pid, reason, battery)
                    actions.append(("SUSPENDED", proc.name, proc.pid))
        return actions

    def _restore_suspended(self, processes: List[ProcessInfo], battery: float):
        """Resume suspended processes when battery returns to normal."""
        for proc in processes:
            if proc.pid in self._suspended_pids:
                ok = ProcessMonitor.resume_process(proc.pid)
                if ok:
                    self._suspended_pids.discard(proc.pid)
                    self._log("RESUMED", proc.name, proc.pid, f"Battery recovered {battery:.0f}%", battery)
