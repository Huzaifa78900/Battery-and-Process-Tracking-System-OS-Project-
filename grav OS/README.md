# ⚡ PowerGuard OS Monitor

> Intelligent Windows battery optimization and real-time system monitoring tool.

---

## 📋 Project Overview

**PowerGuard OS Monitor** is a professional-grade desktop application built in Python that provides:

- **Live battery monitoring** with discharge rate calculation and charge estimation
- **Real-time process management** — view, end, suspend, or reprioritize any process
- **Smart optimization engine** — automatically reduces CPU-heavy process priority or suspends them when battery is critically low
- **Protected Applications (Wishlist)** — users define processes that are never touched by the optimizer
- **Modern dark UI** with animated charts, stat cards, and a sidebar dashboard

The GUI is inspired by tools like Windows Task Manager, MSI Afterburner, and Advanced SystemCare.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔋 Battery Dashboard | Circular gauge, charge/discharge state, time-remaining estimation |
| 📊 Live Graphs | CPU, RAM, and battery history sparklines with pyqtgraph |
| ⚙ Process Manager | Full table with CPU%, Memory, Priority, right-click context menu |
| 🤖 Auto-Optimization | Three-mode engine: Normal / Power Saver / Emergency |
| 🛡 Wishlist | SQLite-persisted list of processes that are always protected |
| 📋 Logs | Full history of all optimization actions, exportable to CSV |
| 🖥 System Tray | Minimize to tray, toast notifications for mode changes |
| ⚙ Settings | Adjust refresh rate, thresholds, notifications, tray behavior |

---

## 🛠 Technologies Used

| Library | Purpose |
|---|---|
| **Python 3.10+** | Core language |
| **PyQt6** | GUI framework |
| **psutil** | Battery, CPU, RAM, and process data |
| **pyqtgraph** | Real-time charts and graphs |
| **SQLite (built-in)** | Persistent storage (wishlist, logs, settings) |
| **threading / QThread** | Background monitoring without GUI freeze |

---

## 📂 Project Structure

```
PowerGuard/
│
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── powerguard.db               # SQLite database (auto-created)
│
├── ui/                         # GUI layer
│   ├── main_window.py          # Main window + sidebar + tray
│   ├── dashboard_page.py       # Home dashboard with graphs
│   ├── process_page.py         # Process manager table
│   ├── battery_page.py         # Battery analytics page
│   ├── wishlist_page.py        # Protected applications manager
│   ├── logs_page.py            # Optimization logs viewer
│   ├── settings_page.py        # User preferences
│   ├── widgets.py              # Reusable UI components
│   └── styles.py               # Dark theme stylesheet
│
├── monitoring/                 # System data collection
│   ├── battery_monitor.py      # Battery stats via psutil
│   ├── system_monitor.py       # CPU / RAM stats
│   ├── process_monitor.py      # Process list + actions
│   └── worker.py               # QThread background loop
│
├── optimization/
│   └── optimizer.py            # Smart optimization engine
│
├── database/
│   └── db_manager.py           # SQLite CRUD operations
│
├── utils/
│   ├── constants.py            # App-wide constants & color palette
│   └── logger.py               # Rotating file + console logger
│
└── logs/
    └── powerguard.log          # Runtime log file (auto-created)
```

---

## 🚀 Installation

### 1. Clone / download the project

```bash
git clone https://github.com/yourname/PowerGuard.git
cd PowerGuard
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python main.py
```

> **Note:** On Windows, run as Administrator if you need to modify process priorities or suspend system-level processes.

---

## ⚙ How the Optimization Engine Works

The `OptimizationEngine` class in `optimization/optimizer.py` operates in three modes:

### 🟢 Normal Mode (Battery > 30%)
- No automatic changes.
- Any previously suspended processes are **resumed**.

### 🟡 Power Saver Mode (Battery ≤ 30%)
- High-CPU (>25%) non-critical processes have their priority **reduced to Below Normal**.
- A warning notification is shown in the tray.

### 🔴 Emergency Mode (Battery ≤ 15%)
- High-CPU non-critical processes are **suspended** (`SIGSTOP` / `SuspendThread`).
- All actions are logged to the database.
- Processes are automatically **resumed** when battery recovers.

### Protected Processes
The optimizer **never touches**:
- Built-in Windows system processes (explorer, svchost, csrss, winlogon, lsass, etc.)
- Any process added by the user to the **Wishlist** (stored in SQLite)

---

## 🖼 Screenshots

> Dashboard — live battery gauge, CPU/RAM stat cards, history graphs  
> Process Manager — full sortable table with right-click menu  
> Battery Analytics — history graph with warning/critical threshold lines  
> Wishlist — one-click protection for popular applications  
> Logs — timestamped log of every optimization action, exportable to CSV  

---

## 📈 Future Improvements

- [ ] Auto-start with Windows (registry integration)
- [ ] GPU usage monitoring
- [ ] Per-application CPU/Memory history graphs
- [ ] Scheduled optimization profiles
- [ ] Dark/Light theme toggle
- [ ] Email/webhook alert when battery is critical
- [ ] Performance score algorithm

---

## ⚠ Disclaimer

This software modifies process priorities and can suspend running applications.  
**Always add important applications to the Wishlist** to ensure they are never affected.  
The software is designed to be safe and will never touch critical Windows system processes.
