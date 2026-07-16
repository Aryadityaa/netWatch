# NetWatch Network Monitor

NetWatch is a professional, modern, dark-themed real-time network diagnostic and host monitoring desktop application built in Python using CustomTkinter, Matplotlib, psutil, and ping3.

It allows you to monitor multiple target hosts simultaneously in background threads, showing real-time latency graphs, calculating rolling packet loss metrics, tracking host outage occurrences, presenting interface bandwidth statistics, and generating comprehensive reports (CSV, PNG, PDF).

---

## Key Features

1. **Active Host Dashboard**
   - Live visual status indicator (Online / Offline / Paused / Stopped).
   - Core metrics cards: Min/Avg/Max Latency, Rolling & Overall Packet Loss, Sent/Received/Failed counters.
   - Real-time active monitoring duration tracker.
   
2. **Real-time Latency History Graph**
   - Embedded Matplotlib canvas drawing line charts updating every second.
   - Quality-of-service color-coded latency indicators: Good (<50ms, Green), Moderate (50-150ms, Yellow), and Poor (>150ms, Red).
   - Background color bands indicating latency thresholds.
   - Failed pings / packet losses explicitly drawn as red "X" marks.
   
3. **NOC Multi-Host Directory**
   - Allows monitoring multiple targets in parallel threads.
   - Summarized directory list mapping active states, packet loss, and average latency.
   - Clickable entries to instantly switch active focus.

4. **Network Interface Diagnostics**
   - Lists all active network cards with IP, MAC, Netmask, and Broadcast details.
   - Dynamically calculates real-time Upload and Download speeds every 5 seconds.

5. **Exporters & Reports**
   - **Ping History:** Export full ping sequence data directly to CSV.
   - **Outage Logs:** Export compiled outage occurrences to CSV.
   - **Latency Charts:** Save current history chart snapshot to PNG.
   - **Health Reports:** Generate a professional PDF diagnostic report combining metrics summary tables, outage lists, and the embedded latency graph.

6. **Customizable Settings**
   - Dynamic slide adjustments for Ping Intervals (0.5s to 10s).
   - Timeout thresholds (500ms to 5000ms).
   - Display graphs sample window sizes (50 to 300 samples).
   - Real-time GUI theme switching (Dark / Light / System).
   - Sound alerts and desktop notification toggles.
   - "Restore Defaults" option.

7. **Proactive Notifications**
   - Audio warning beeps and Windows desktop toast notifications on status transitions:
     - Target host goes Offline (Dual low-tone sound + desktop toast).
     - Target host recovers Online (Triple high-tone sound + desktop toast).
     - Rolling packet loss exceeds 20% (Warning beep + desktop toast).
     - Latency exceeds 200 ms (Warning beep + desktop toast).

8. **Event Log & Outage Log View**
   - Log viewer with console aesthetics and log level color coding.
   - Auto-refreshes logs by reading `logs/netwatch.log` and active outages.

---

## Installation & Setup

### Prerequisites
- Python 3.12+
- UV (Recommended for clean environment management) or standard pip

### Setup Virtual Environment and Install Dependencies

Using **UV**:
```bash
# Create a local virtual environment
uv venv

# Install required dependencies
uv pip install -r requirements.txt
```

Using **pip**:
```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Application
```bash
# Run using Python
python main.py
```

---

## Non-Administrator Fallback (System Ping Parsing)
The Python `ping3` library uses raw socket requests, which normally require Administrator permissions on Windows. 
NetWatch is engineered with a **system ping fallback mechanism**. If the application detects a raw socket permission error, it automatically falls back to spawning Windows native `ping.exe` commands in a hidden subprocess and parsing the output. This ensures **NetWatch runs seamlessly without requiring administrator privileges**.

---

## Keyboard Shortcuts

- `Ctrl + D`: Switch to **Dashboard** View
- `Ctrl + I`: Switch to **Interfaces** View
- `Ctrl + L`: Switch to **Logs & Outages** View
- `Ctrl + R`: Switch to **Reports & Export** View
- `Ctrl + S`: Switch to **Settings** View
- `Ctrl + Q`: **Exit** Application

---

## Packaging into a Standalone Executable (.exe)

You can compile NetWatch into a single, standalone executable for Windows using PyInstaller:

1. Install PyInstaller in your environment:
   ```bash
   pip install pyinstaller
   ```
2. Run the build command:
   ```bash
   pyinstaller --noconsole --onefile --clean --name "NetWatch" main.py
   ```
3. Find your standalone executable `NetWatch.exe` inside the `dist/` directory!
