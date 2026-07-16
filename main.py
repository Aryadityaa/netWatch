import os
import sys
import customtkinter as ctk
import logging

# Ensure base directory is on path for module resolution
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.logger import setup_logger
from utils.helpers import SettingsManager, play_sound, show_desktop_notification
from utils.constants import APP_NAME, DEFAULT_HOSTS

# Initialize Logging
logger = setup_logger()

# Import views
from gui.sidebar import Sidebar
from gui.dashboard import DashboardView
from gui.interfaces import InterfacesView
from gui.logs import LogsView
from gui.reports import ReportsView
from gui.settings import SettingsView

class NetWatchApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        logger.info("Application starting...")

        # Load configurations
        self.settings = SettingsManager.load()

        # Window properties
        self.title(f"{APP_NAME} - Real-time Network Monitoring Diagnostics")
        self.geometry("1100x680")
        self.minimum_size(1000, 600)

        # Set theme styling
        ctk.set_appearance_mode(self.settings.get("theme", "Dark"))
        ctk.set_default_color_theme("blue")  # modern, sleek blue palette

        # Configure root layout (2 columns: Sidebar and Content Frame)
        self.grid_columnconfigure(0, weight=0)  # Sidebar fixed
        self.grid_columnconfigure(1, weight=1)  # Content frame fills
        self.grid_rowconfigure(0, weight=1)

        # List of background monitors
        self.monitors = []

        # -------------------------------------------------------------
        # View Container Setup
        # -------------------------------------------------------------
        self.content_container = ctk.CTkFrame(self, fg_color="transparent")
        self.content_container.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.content_container.grid_rowconfigure(0, weight=1)
        self.content_container.grid_columnconfigure(0, weight=1)

        # 1. Navigation Sidebar
        self.sidebar = Sidebar(self, on_navigate_callback=self.show_view)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # 2. Setup Default Hosts Monitoring on Startup
        self._initialize_default_monitors()

        # 3. Instantiate Views
        self.views = {
            "dashboard": DashboardView(
                self.content_container, 
                self.monitors, 
                on_monitors_changed_callback=self._on_monitors_changed
            ),
            "interfaces": InterfacesView(self.content_container),
            "logs": LogsView(self.content_container),
            "reports": ReportsView(self.content_container, self.monitors),
            "settings": SettingsView(self.content_container, on_save_callback=self._on_settings_saved)
        }

        # Synchronize logs view monitors
        self.views["logs"].set_monitors(self.monitors)

        # -------------------------------------------------------------
        # Show Default View & Register Keyboard Shortcuts
        # -------------------------------------------------------------
        self.show_view("dashboard")
        self.sidebar.select_item("dashboard")
        
        self._bind_keyboard_shortcuts()

        # Handle window clean shutdown event
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        logger.info("Application started successfully.")

    def _initialize_default_monitors(self):
        """
        Instantiate and start HostMonitors for default hosts list.
        """
        from core.monitor import HostMonitor
        
        interval = self.settings.get("ping_interval", 1.0)
        timeout = self.settings.get("timeout_ms", 2000)
        sample_size = self.settings.get("graph_sample_size", 100)

        for host in DEFAULT_HOSTS:
            on_ping = lambda res, stats, h=host: self._on_monitor_ping(h, res, stats)
            on_status = lambda h, status, outage: self._on_monitor_status_change(h, status, outage)
            on_alert = lambda h, alert_type, msg: self._on_monitor_alert(h, alert_type, msg)

            monitor = HostMonitor(
                host=host,
                interval=interval,
                timeout_ms=timeout,
                sample_size=sample_size,
                on_ping_callback=on_ping,
                on_status_change_callback=on_status,
                on_alert_callback=on_alert
            )
            self.monitors.append(monitor)
            monitor.start()

    def show_view(self, view_name: str):
        """
        Switch visible frame in the content container.
        """
        # Hide all views
        for view in self.views.values():
            view.grid_forget()
            
        # Show active view
        active_view = self.views.get(view_name)
        if active_view:
            active_view.grid(row=0, column=0, sticky="nsew")
            
            # Specific updates when opening logs or reports
            if view_name == "logs":
                self.views["logs"].update_outages()
                self.views["logs"].refresh_logs()
            elif view_name == "reports":
                self.views["reports"].update_monitors(self.monitors)

    def _on_monitors_changed(self, new_monitors_list: list):
        self.monitors = new_monitors_list
        # Sync listings on report and log pages
        self.views["reports"].update_monitors(self.monitors)
        self.views["logs"].set_monitors(self.monitors)

    def _on_settings_saved(self, new_settings: dict):
        self.settings = new_settings
        # Inform dashboard to apply settings modifications to active monitors
        self.views["dashboard"].update_settings(new_settings)
        logger.info("Settings update applied to background monitors.")

    # -------------------------------------------------------------
    # Global Monitor Listener router (relays to dashboard if view matches)
    # -------------------------------------------------------------
    def _on_monitor_ping(self, host: str, result, stats: dict):
        dashboard = self.views["dashboard"]
        dashboard._on_monitor_ping(host, result, stats)

    def _on_monitor_status_change(self, host: str, status: str, outage):
        dashboard = self.views["dashboard"]
        dashboard._on_monitor_status_change(host, status, outage)

    def _on_monitor_alert(self, host: str, alert_type: str, message: str):
        dashboard = self.views["dashboard"]
        dashboard._on_monitor_alert(host, alert_type, message)

    # -------------------------------------------------------------
    # Hotkey Bindings
    # -------------------------------------------------------------
    def _bind_keyboard_shortcuts(self):
        # Keyboard Navigation Bindings
        self.bind("<Control-d>", lambda e: self._navigate_to_shortcut("dashboard"))
        self.bind("<Control-i>", lambda e: self._navigate_to_shortcut("interfaces"))
        self.bind("<Control-l>", lambda e: self._navigate_to_shortcut("logs"))
        self.bind("<Control-r>", lambda e: self._navigate_to_shortcut("reports"))
        self.bind("<Control-s>", lambda e: self._navigate_to_shortcut("settings"))
        
        # Escape key exits About or dialog popups if focused, etc.
        self.bind("<Control-q>", lambda e: self.on_close())

    def _navigate_to_shortcut(self, name: str):
        self.sidebar.select_item(name)
        self.show_view(name)

    # -------------------------------------------------------------
    # Safe Cleanup on Close
    # -------------------------------------------------------------
    def on_close(self):
        logger.info("Closing application... Stopping background threads.")
        
        # Show status in logs
        for monitor in self.monitors:
            monitor.stop()
            
        logger.info("Background monitor threads stopped. Destroying UI.")
        self.destroy()
        sys.exit(0)

if __name__ == "__main__":
    # Create required app directories
    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "exports"), exist_ok=True)
    
    app = NetWatchApp()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        app.on_close()
