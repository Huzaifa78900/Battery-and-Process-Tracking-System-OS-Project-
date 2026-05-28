"""
PowerGuard OS Monitor - System Monitor
Collects CPU and RAM statistics.
"""

import psutil
from dataclasses import dataclass
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SystemSnapshot:
    cpu_percent: float
    ram_percent: float
    ram_used_gb: float
    ram_total_gb: float
    cpu_freq_mhz: float
    cpu_cores: int
    cpu_threads: int


class SystemMonitor:
    """Reads CPU and RAM information."""

    def __init__(self):
        self._cpu_cores = psutil.cpu_count(logical=False) or 1
        self._cpu_threads = psutil.cpu_count(logical=True) or 1
        # Prime the CPU percent counter so the first real reading
        # returns an actual value instead of 0.0
        psutil.cpu_percent(interval=None)

    def get_snapshot(self) -> SystemSnapshot:
        try:
            cpu_pct = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            ram_pct = vm.percent
            ram_used = vm.used / (1024 ** 3)
            ram_total = vm.total / (1024 ** 3)

            freq = psutil.cpu_freq()
            freq_mhz = round(freq.current, 0) if freq else 0.0

            return SystemSnapshot(
                cpu_percent=round(cpu_pct, 1),
                ram_percent=round(ram_pct, 1),
                ram_used_gb=round(ram_used, 2),
                ram_total_gb=round(ram_total, 2),
                cpu_freq_mhz=freq_mhz,
                cpu_cores=self._cpu_cores,
                cpu_threads=self._cpu_threads,
            )
        except Exception as e:
            logger.error(f"System snapshot error: {e}")
            return SystemSnapshot(0, 0, 0, 0, 0, self._cpu_cores, self._cpu_threads)
