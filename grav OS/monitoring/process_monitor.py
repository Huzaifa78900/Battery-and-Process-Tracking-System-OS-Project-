"""
PowerGuard OS Monitor - Process Monitor
Collects running process data using psutil.
"""

import psutil
from dataclasses import dataclass
from typing import List, Optional
from utils.logger import get_logger
from utils.constants import CRITICAL_SYSTEM_PROCESSES, HIGH_CPU_THRESHOLD, HIGH_MEM_THRESHOLD

logger = get_logger(__name__)


@dataclass
class ProcessInfo:
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    status: str
    priority: str
    is_critical: bool
    is_high_cpu: bool
    is_high_mem: bool


# Map psutil priority constants → human labels
_PRIORITY_MAP = {
    psutil.ABOVE_NORMAL_PRIORITY_CLASS: "Above Normal",
    psutil.BELOW_NORMAL_PRIORITY_CLASS: "Below Normal",
    psutil.HIGH_PRIORITY_CLASS:         "High",
    psutil.IDLE_PRIORITY_CLASS:         "Idle",
    psutil.NORMAL_PRIORITY_CLASS:       "Normal",
    psutil.REALTIME_PRIORITY_CLASS:     "Realtime",
} if hasattr(psutil, "NORMAL_PRIORITY_CLASS") else {}


def _priority_label(proc: psutil.Process) -> str:
    try:
        nice = proc.nice()
        if hasattr(psutil, "NORMAL_PRIORITY_CLASS"):
            return _PRIORITY_MAP.get(nice, str(nice))
        # Unix
        if nice < 0:
            return "High"
        if nice == 0:
            return "Normal"
        return "Low"
    except Exception:
        return "N/A"


class ProcessMonitor:
    """Collects real-time process data."""

    def __init__(self):
        self._cache = {}
        self._cpu_count = psutil.cpu_count(logical=True) or 1

    def get_processes(self) -> List[ProcessInfo]:
        """Return list of ProcessInfo for all running processes."""
        processes = []
        pids = psutil.pids()
        active_pids = set()

        for pid in pids:
            try:
                # Retrieve from cache or create new Process object
                if pid in self._cache:
                    proc = self._cache[pid]
                    try:
                        # Verify if process object is still valid and not a recycled PID
                        proc.create_time()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        proc = psutil.Process(pid)
                        proc.cpu_percent(interval=None)  # initialize CPU reading
                        self._cache[pid] = proc
                else:
                    proc = psutil.Process(pid)
                    proc.cpu_percent(interval=None)  # initialize CPU reading
                    self._cache[pid] = proc

                active_pids.add(pid)

                name = proc.name() or "Unknown"
                status = proc.status() or "unknown"
                
                try:
                    mem_info = proc.memory_info()
                    mem_bytes = mem_info.rss if mem_info else 0
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    mem_bytes = 0

                mem_mb = mem_bytes / (1024 * 1024)

                # Fetch delta CPU since last call, normalized across logical cores
                cpu_raw = proc.cpu_percent(interval=None)
                cpu = cpu_raw / self._cpu_count

                priority = _priority_label(proc)
                is_critical = name.lower() in CRITICAL_SYSTEM_PROCESSES

                processes.append(ProcessInfo(
                    pid=pid,
                    name=name,
                    cpu_percent=round(cpu, 1),
                    memory_mb=round(mem_mb, 1),
                    status=status,
                    priority=priority,
                    is_critical=is_critical,
                    is_high_cpu=cpu > HIGH_CPU_THRESHOLD,
                    is_high_mem=mem_mb > HIGH_MEM_THRESHOLD,
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
            except Exception as e:
                logger.debug(f"Process read error (pid={pid}): {e}")
                continue

        # Purge dead PIDs from cache
        for cached_pid in list(self._cache.keys()):
            if cached_pid not in active_pids:
                self._cache.pop(cached_pid, None)

        return processes

    @staticmethod
    def kill_process(pid: int) -> bool:
        """Terminate a process by PID."""
        try:
            p = psutil.Process(pid)
            if p.name().lower() in CRITICAL_SYSTEM_PROCESSES:
                logger.warning(f"Refused to kill critical process {p.name()} ({pid})")
                return False
            p.kill()
            logger.info(f"Killed process {p.name()} ({pid})")
            return True
        except Exception as e:
            logger.error(f"Kill process {pid} error: {e}")
            return False

    @staticmethod
    def suspend_process(pid: int) -> bool:
        """Suspend a process."""
        try:
            p = psutil.Process(pid)
            if p.name().lower() in CRITICAL_SYSTEM_PROCESSES:
                logger.warning(f"Refused to suspend critical process {p.name()} ({pid})")
                return False
            p.suspend()
            logger.info(f"Suspended process {p.name()} ({pid})")
            return True
        except Exception as e:
            logger.error(f"Suspend process {pid} error: {e}")
            return False

    @staticmethod
    def resume_process(pid: int) -> bool:
        """Resume a suspended process."""
        try:
            p = psutil.Process(pid)
            p.resume()
            logger.info(f"Resumed process {p.name()} ({pid})")
            return True
        except Exception as e:
            logger.error(f"Resume process {pid} error: {e}")
            return False

    @staticmethod
    def set_priority(pid: int, priority_class) -> bool:
        """Set process priority."""
        try:
            p = psutil.Process(pid)
            if p.name().lower() in CRITICAL_SYSTEM_PROCESSES:
                return False
            p.nice(priority_class)
            return True
        except Exception as e:
            logger.error(f"Set priority {pid} error: {e}")
            return False
