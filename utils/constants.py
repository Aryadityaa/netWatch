import os

# Application Info
APP_NAME = "NetWatch"
APP_VERSION = "1.0.0"

# Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

# File Paths
LOG_FILE = os.path.join(LOG_DIR, "netwatch.log")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

# Defaults
DEFAULT_HOSTS = ["8.8.8.8", "google.com", "1.1.1.1"]
DEFAULT_PING_INTERVAL = 1.0  # seconds
DEFAULT_TIMEOUT = 2000       # milliseconds (2.0s)
DEFAULT_GRAPH_SAMPLE_SIZE = 100
DEFAULT_THEME = "Dark"
DEFAULT_AUTO_SAVE_LOGS = True
DEFAULT_NOTIFICATION_SOUNDS = True

# UI Styling & Colors
COLOR_BG_DARK = "#1a1a24"
COLOR_SIDEBAR_DARK = "#111118"
COLOR_CARD_DARK = "#222230"
COLOR_CARD_BORDER_DARK = "#2c2c3e"

COLOR_BG_LIGHT = "#f3f4f6"
COLOR_SIDEBAR_LIGHT = "#e5e7eb"
COLOR_CARD_LIGHT = "#ffffff"
COLOR_CARD_BORDER_LIGHT = "#d1d5db"

# Status colors
COLOR_ONLINE = "#2ecc71"    # Green
COLOR_MODERATE = "#f1c40f"  # Yellow/Orange
COLOR_OFFLINE = "#e74c3c"   # Red

# Thresholds (ms)
LATENCY_GOOD = 50.0
LATENCY_MODERATE = 150.0

# Alerting Thresholds
ALERT_PACKET_LOSS_THRESHOLD = 20.0  # percentage
ALERT_LATENCY_THRESHOLD = 200.0     # ms
