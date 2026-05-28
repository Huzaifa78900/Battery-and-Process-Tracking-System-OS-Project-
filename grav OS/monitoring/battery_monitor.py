"""
PowerGuard OS Monitor - Battery Monitor
Reads real-time battery stats using psutil.
Calculates discharge/charge rates and time estimates from history
instead of relying on psutil's often-inaccurate secsleft value.
"""

import psutil
import time
from dataclasses import dataclass
from typing import Optional, List
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class BatterySnapshot:
    percentage: float
    is_charging: bool
    time_left_seconds: Optional[int]      # estimated time remaining on battery
    time_to_full_seconds: Optional[int]   # estimated time to 100% when charging
    discharge_rate: float = 0.0           # %/hour estimated


class BatteryMonitor:
    """Reads battery information and calculates discharge/charge rates."""

    def __init__(self):
        self._history: List[tuple] = []   # (timestamp, percentage, is_charging)
        self._max_history = 200           # keep ~10 min of readings at 3s interval

    def get_snapshot(self) -> Optional[BatterySnapshot]:
        """Return current battery snapshot, or None if no battery found."""
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                # Desktop or battery info unavailable — return simulated data
                return BatterySnapshot(
                    percentage=100.0,
                    is_charging=True,
                    time_left_seconds=None,
                    time_to_full_seconds=0,
                    discharge_rate=0.0,
                )

            pct = battery.percent
            plugged = battery.power_plugged

            now = time.time()

            # Clear history if plugged/unplugged state changed to prevent rate calculation mixing
            if self._history and self._history[-1][2] != plugged:
                self._history.clear()

            self._history.append((now, pct, plugged))
            # Trim history
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

            discharge_rate = self._calc_rate(discharging=True)
            charge_rate = self._calc_rate(discharging=False)

            # Calculate time estimates from OUR OWN rate data
            time_left = None
            time_to_full = None

            if not plugged:
                # Discharging — estimate time remaining
                if discharge_rate > 0.1:
                    hours_left = pct / discharge_rate
                    time_left = int(hours_left * 3600)
                    # Sanity cap: max 48 hours
                    if time_left > 48 * 3600:
                        time_left = None
                else:
                    # Fallback to psutil if our own rate is too low/not ready
                    secs = battery.secsleft
                    if secs not in (psutil.POWER_TIME_UNLIMITED,
                                    psutil.POWER_TIME_UNKNOWN, -1, -2) and 0 < secs < 48 * 3600:
                        time_left = int(secs)
            else:
                # Charging — estimate time to full
                if charge_rate > 0.1 and pct < 100:
                    hours_to_full = (100.0 - pct) / charge_rate
                    time_to_full = int(hours_to_full * 3600)
                    if time_to_full > 24 * 3600:
                        time_to_full = None
                elif pct >= 100:
                    time_to_full = 0

            return BatterySnapshot(
                percentage=round(pct, 1),
                is_charging=plugged,
                time_left_seconds=time_left,
                time_to_full_seconds=time_to_full,
                discharge_rate=round(discharge_rate, 2),
            )
        except Exception as e:
            logger.error(f"Battery read error: {e}")
            return None

    def _calc_rate(self, discharging: bool = True) -> float:
        """
        Calculate %/hour rate from recent history.
        For discharging: positive means draining.
        For charging: positive means gaining.
        """
        # Since we clear history on state change, self._history only contains matching states
        if len(self._history) < 2:
            return 0.0

        oldest_ts, oldest_pct, _ = self._history[0]
        newest_ts, newest_pct, _ = self._history[-1]

        elapsed_hours = (newest_ts - oldest_ts) / 3600.0
        if elapsed_hours < 0.005:  # need at least ~18 seconds of data for stability
            return 0.0

        if discharging:
            delta = oldest_pct - newest_pct  # positive = draining
        else:
            delta = newest_pct - oldest_pct  # positive = charging

        rate = delta / elapsed_hours
        return max(rate, 0.0)

    @staticmethod
    def format_time(seconds: Optional[int]) -> str:
        """Format seconds as h m string."""
        if seconds is None:
            return "Calculating…"
        if seconds <= 0:
            return "Full"
        h = seconds // 3600
        m = (seconds % 3600) // 60
        if h > 0:
            return f"{h}h {m}m"
        return f"{m}m"
