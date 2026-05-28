"""
PowerGuard OS Monitor - Application Constants
"""

APP_NAME = "PowerGuard OS Monitor"
APP_VERSION = "1.0.0"
AUTHOR = "PowerGuard Team"

# Battery thresholds
BATTERY_NORMAL = 50       # Above this → Normal Mode
BATTERY_WARNING = 30      # Below this → Warning Mode
BATTERY_CRITICAL = 15     # Below this → Critical Mode

# Process refresh interval (seconds)
REFRESH_INTERVAL = 3

# CPU / Memory alert thresholds
HIGH_CPU_THRESHOLD = 25.0    # % — highlight above this
HIGH_MEM_THRESHOLD = 500     # MB  — highlight above this

# Processes that must NEVER be touched
CRITICAL_SYSTEM_PROCESSES = {
    "system", "system idle process", "registry", "smss.exe",
    "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "svchost.exe", "explorer.exe", "dwm.exe",
    "taskhost.exe", "taskhostw.exe", "spoolsv.exe", "audiodg.exe",
    "fontdrvhost.exe", "sihost.exe", "shellexperiencehost.exe",
    "startmenuexperiencehost.exe", "searchindexer.exe", "searchhost.exe",
    "runtimebroker.exe", "securityhealthservice.exe",
    "powerguard.exe", "python.exe", "pythonw.exe",
}

# Color palette (dark theme)
COLOR_BG_DARK      = "#0D0F14"
COLOR_BG_PANEL     = "#151820"
COLOR_BG_CARD      = "#1C2030"
COLOR_BORDER       = "#252A3A"
COLOR_ACCENT_BLUE  = "#4FC3F7"
COLOR_ACCENT_GREEN = "#00E676"
COLOR_ACCENT_AMBER = "#FFB300"
COLOR_ACCENT_RED   = "#FF5252"
COLOR_TEXT_PRIMARY = "#E8EAF0"
COLOR_TEXT_MUTED   = "#6B7280"
COLOR_SIDEBAR      = "#111318"
