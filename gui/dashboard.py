import customtkinter as ctk
import time
from datetime import datetime
from gui.graph import LiveGraph
from core.monitor import HostMonitor
from utils.validators import is_valid_host
from utils.helpers import format_duration, play_sound, show_desktop_notification, SettingsManager
from utils.constants import (
    COLOR_ONLINE,
    COLOR_MODERATE,
    COLOR_OFFLINE,
    DEFAULT_HOSTS
)

class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, monitors_list, on_monitors_changed_callback):
        super().__init__(parent, fg_color="transparent")
        self.monitors = monitors_list
        self.on_monitors_changed = on_monitors_changed_callback
        
        # Load active configurations
        self.settings = SettingsManager.load()
        self.selected_monitor = None

        # Grid configuration for main layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1) # Graph row expands

        # -------------------------------------------------------------
        # 1. Top Control Bar (Host Selector + Operations)
        # -------------------------------------------------------------
        self.control_bar = ctk.CTkFrame(self)
        self.control_bar.grid(row=0, column=0, padx=25, pady=(20, 10), sticky="ew")

        # Host Selector Dropdown
        self.select_lbl = ctk.CTkLabel(self.control_bar, text="Target Host:", font=ctk.CTkFont(family="Helvetica", size=12, weight="bold"))
        self.select_lbl.pack(side="left", padx=(15, 5), pady=12)
        
        self.host_var = ctk.StringVar(value="Select Host")
        self.host_menu = ctk.CTkOptionMenu(
            self.control_bar,
            variable=self.host_var,
            values=["Select Host"],
            command=self._on_host_selected,
            width=140
        )
        self.host_menu.pack(side="left", padx=5, pady=12)

        # Control Buttons
        self.start_btn = ctk.CTkButton(self.control_bar, text="Resume", width=70, fg_color="#10b981", hover_color="#059669", command=self._resume_selected)
        self.start_btn.pack(side="left", padx=5, pady=12)

        self.pause_btn = ctk.CTkButton(self.control_bar, text="Pause", width=70, fg_color="#f59e0b", hover_color="#d97706", command=self._pause_selected)
        self.pause_btn.pack(side="left", padx=5, pady=12)

        self.stop_btn = ctk.CTkButton(self.control_bar, text="Stop", width=70, fg_color="#ef4444", hover_color="#dc2626", command=self._stop_selected)
        self.stop_btn.pack(side="left", padx=5, pady=12)

        self.remove_btn = ctk.CTkButton(self.control_bar, text="Remove", width=70, fg_color="gray", hover_color="#4b5563", command=self._remove_selected)
        self.remove_btn.pack(side="left", padx=5, pady=12)

        # Add Host Input
        self.add_btn = ctk.CTkButton(self.control_bar, text="Add Host", width=90, command=self._add_host)
        self.add_btn.pack(side="right", padx=(5, 15), pady=12)

        self.host_entry = ctk.CTkEntry(self.control_bar, placeholder_text="IP or Domain Name", width=180)
        self.host_entry.pack(side="right", padx=5, pady=12)
        self.host_entry.bind("<Return>", lambda e: self._add_host())

        # -------------------------------------------------------------
        # 2. Upper Metrics Grid (Cards)
        # -------------------------------------------------------------
        self.metrics_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_frame.grid(row=1, column=0, padx=25, pady=5, sticky="ew")
        self.metrics_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        # Card 1: Status
        self.card_status = self._create_metric_card(self.metrics_frame, 0, "HOST STATUS", "OFFLINE", color=COLOR_OFFLINE)
        # Card 2: Latencies
        self.card_latency = self._create_multi_metric_card(
            self.metrics_frame, 1, "LATENCY STATS", 
            [("Min", "0.0 ms"), ("Avg", "0.0 ms"), ("Max", "0.0 ms")]
        )
        # Card 3: Packet Loss
        self.card_loss = self._create_progress_metric_card(self.metrics_frame, 2, "PACKET LOSS", "0.0%")
        # Card 4: Counters
        self.card_counters = self._create_multi_metric_card(
            self.metrics_frame, 3, "PING COUNTERS", 
            [("Sent", "0"), ("Success", "0"), ("Failed", "0")]
        )
        # Card 5: Duration
        self.card_duration = self._create_multi_metric_card(
            self.metrics_frame, 4, "TIME METRICS", 
            [("Last Response", "N/A"), ("Duration", "00:00:00")]
        )

        # -------------------------------------------------------------
        # 3. Center Live Graph
        # -------------------------------------------------------------
        self.graph_container = ctk.CTkFrame(self)
        self.graph_container.grid(row=2, column=0, padx=25, pady=5, sticky="nsew")
        
        self.graph = LiveGraph(self.graph_container)
        self.graph.pack(fill="both", expand=True, padx=10, pady=10)

        # -------------------------------------------------------------
        # 4. Bottom Panel (NOC Directory & Outages)
        # -------------------------------------------------------------
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.grid(row=3, column=0, padx=25, pady=(5, 20), sticky="ew")
        self.bottom_frame.grid_columnconfigure((0, 1), weight=1)

        # Bottom Left: NOC Multi-Host Status Directory
        self.noc_frame = ctk.CTkFrame(self.bottom_frame, height=180)
        self.noc_frame.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        self.noc_frame.grid_rowconfigure(1, weight=1)
        self.noc_frame.grid_columnconfigure(0, weight=1)

        self.noc_title = ctk.CTkLabel(self.noc_frame, text="NOC - Active Host Directory", font=ctk.CTkFont(family="Helvetica", size=14, weight="bold"))
        self.noc_title.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.noc_container = ctk.CTkScrollableFrame(self.noc_frame)
        self.noc_container.grid(row=1, column=0, padx=15, pady=(5, 10), sticky="nsew")

        # Bottom Right: Recent Outages
        self.outages_frame = ctk.CTkFrame(self.bottom_frame, height=180)
        self.outages_frame.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        self.outages_frame.grid_rowconfigure(1, weight=1)
        self.outages_frame.grid_columnconfigure(0, weight=1)

        self.outages_title = ctk.CTkLabel(self.outages_frame, text="Recent Outages (Current Host)", font=ctk.CTkFont(family="Helvetica", size=14, weight="bold"))
        self.outages_title.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")

        self.outages_container = ctk.CTkScrollableFrame(self.outages_frame)
        self.outages_container.grid(row=1, column=0, padx=15, pady=(5, 10), sticky="nsew")

        # Initialize monitor dropdown and lists
        self._refresh_monitors_ui()
        self._poll_stats()

    # -------------------------------------------------------------
    # UI Component Creators
    # -------------------------------------------------------------
    def _create_metric_card(self, parent, col, title, initial_val, color=None):
        card = ctk.CTkFrame(parent)
        card.grid(row=0, column=col, padx=5, pady=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        t_lbl = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(family="Helvetica", size=10, weight="bold"), text_color="gray")
        t_lbl.grid(row=0, column=0, padx=10, pady=(10, 2), sticky="w")

        v_lbl = ctk.CTkLabel(
            card, 
            text=initial_val, 
            font=ctk.CTkFont(family="Helvetica", size=20, weight="bold"),
            text_color=color if color else ("gray10", "gray90")
        )
        v_lbl.grid(row=1, column=0, padx=10, pady=(2, 12), sticky="w")
        return {"frame": card, "val": v_lbl}

    def _create_multi_metric_card(self, parent, col, title, items):
        card = ctk.CTkFrame(parent)
        card.grid(row=0, column=col, padx=5, pady=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        t_lbl = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(family="Helvetica", size=10, weight="bold"), text_color="gray")
        t_lbl.grid(row=0, column=0, padx=10, pady=(10, 2), sticky="w")

        labels_dict = {}
        row = 1
        for label, val in items:
            lbl_frame = ctk.CTkFrame(card, fg_color="transparent")
            lbl_frame.grid(row=row, column=0, padx=10, pady=1, sticky="ew")
            
            # Left key name
            k_lbl = ctk.CTkLabel(lbl_frame, text=f"{label}:", font=ctk.CTkFont(family="Helvetica", size=11), text_color="gray")
            k_lbl.pack(side="left")
            
            # Right value
            v_lbl = ctk.CTkLabel(lbl_frame, text=val, font=ctk.CTkFont(family="Helvetica", size=11, weight="bold"))
            v_lbl.pack(side="right")
            
            labels_dict[label] = v_lbl
            row += 1
            
        # Add padding at the bottom
        spacer = ctk.CTkLabel(card, text="", height=4)
        spacer.grid(row=row, column=0)
        return {"frame": card, "items": labels_dict}

    def _create_progress_metric_card(self, parent, col, title, initial_val):
        card = ctk.CTkFrame(parent)
        card.grid(row=0, column=col, padx=5, pady=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        t_lbl = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(family="Helvetica", size=10, weight="bold"), text_color="gray")
        t_lbl.grid(row=0, column=0, padx=10, pady=(10, 2), sticky="w")

        v_lbl = ctk.CTkLabel(card, text=initial_val, font=ctk.CTkFont(family="Helvetica", size=16, weight="bold"))
        v_lbl.grid(row=1, column=0, padx=10, pady=(2, 2), sticky="w")

        progress = ctk.CTkProgressBar(card, height=8, width=100)
        progress.grid(row=2, column=0, padx=10, pady=(2, 12), sticky="ew")
        progress.set(0.0)
        
        return {"frame": card, "val": v_lbl, "progress": progress}

    # -------------------------------------------------------------
    # Control Actions
    # -------------------------------------------------------------
    def _on_host_selected(self, host: str):
        for monitor in self.monitors:
            if monitor.host == host:
                self.selected_monitor = monitor
                # Instantly update graph
                with monitor.lock:
                    self.graph.update_graph(monitor.ping_history, self.settings.get("graph_sample_size", 100))
                self._update_metrics_display()
                self._update_outages_display()
                break

    def _add_host(self):
        host = self.host_entry.get().strip()
        if not host:
            return
            
        if not is_valid_host(host):
            self.host_entry.configure(border_color="#ef4444")
            self.after(2000, lambda: self.host_entry.configure(border_color=("gray60", "gray40")))
            return

        # Check if already monitoring
        existing = [m.host for m in self.monitors]
        if host in existing:
            self._on_host_selected(host)
            self.host_var.set(host)
            self.host_entry.delete(0, "end")
            return

        # Create monitor
        interval = self.settings.get("ping_interval", 1.0)
        timeout = self.settings.get("timeout_ms", 2000)
        sample_size = self.settings.get("graph_sample_size", 100)

        # Callbacks
        on_ping = lambda res, stats: self._on_monitor_ping(host, res, stats)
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
        self.selected_monitor = monitor
        
        # Start monitoring immediately
        monitor.start()
        
        self.host_var.set(host)
        self.host_entry.delete(0, "end")
        
        # Refresh host lists
        self._refresh_monitors_ui()
        self.on_monitors_changed(self.monitors)

    def _resume_selected(self):
        if self.selected_monitor:
            self.selected_monitor.start()
            self._update_metrics_display()

    def _pause_selected(self):
        if self.selected_monitor:
            self.selected_monitor.pause()
            self._update_metrics_display()

    def _stop_selected(self):
        if self.selected_monitor:
            self.selected_monitor.stop()
            self._update_metrics_display()

    def _remove_selected(self):
        if not self.selected_monitor:
            return
            
        monitor = self.selected_monitor
        monitor.stop()
        self.monitors.remove(monitor)
        
        # Set next available or clear
        if self.monitors:
            self.selected_monitor = self.monitors[0]
            self.host_var.set(self.selected_monitor.host)
        else:
            self.selected_monitor = None
            self.host_var.set("Select Host")
            self._clear_metrics_display()
            self.graph.update_graph([])
            
        self._refresh_monitors_ui()
        self.on_monitors_changed(self.monitors)

    # -------------------------------------------------------------
    # State Listeners & Callbacks (from Monitors)
    # -------------------------------------------------------------
    def _on_monitor_ping(self, host: str, result, stats: dict):
        # Update graph if it's the currently selected host
        if self.selected_monitor and self.selected_monitor.host == host:
            # Safely schedule update in main thread via CustomTkinter after queue
            self.after(0, lambda: self._update_active_host_ui(result, stats))

    def _on_monitor_status_change(self, host: str, status: str, outage):
        # Play sounds / trigger notifications
        play_sounds = self.settings.get("notification_sounds", True)
        
        if status == "Offline":
            if play_sounds:
                play_sound("offline")
            show_desktop_notification(
                title="Host Offline Alert!",
                message=f"NetWatch detected that target host '{host}' has gone OFFLINE."
            )
        elif status == "Online":
            if play_sounds:
                play_sound("online")
            duration_str = format_duration(outage.duration_seconds)
            show_desktop_notification(
                title="Host Recovered!",
                message=f"Host '{host}' is back ONLINE after an outage of {duration_str}."
            )

        # Trigger outages log refresh in UI
        if self.selected_monitor and self.selected_monitor.host == host:
            self.after(0, self._update_outages_display)

    def _on_monitor_alert(self, host: str, alert_type: str, message: str):
        play_sounds = self.settings.get("notification_sounds", True)
        if play_sounds:
            play_sound("warning")
            
        title = "Packet Loss Warning" if alert_type == "packet_loss" else "High Latency Warning"
        show_desktop_notification(title=title, message=f"[{host}] {message}")

    # -------------------------------------------------------------
    # UI Renderers and Updaters
    # -------------------------------------------------------------
    def _update_active_host_ui(self, result, stats: dict):
        if not self.selected_monitor:
            return
            
        # Draw graph
        self.graph.update_graph(
            self.selected_monitor.ping_history, 
            self.settings.get("graph_sample_size", 100)
        )
        self._update_metrics_display()

    def _update_metrics_display(self):
        if not self.selected_monitor:
            self._clear_metrics_display()
            return
            
        stats = self.selected_monitor.get_stats()
        
        # Status Card
        state = stats["state"]
        color = COLOR_ONLINE if state == "Online" else COLOR_OFFLINE if state == "Offline" else COLOR_MODERATE
        self.card_status["val"].configure(text=state.upper(), text_color=color)

        # Latency Card
        self.card_latency["items"]["Min"].configure(text=f"{stats['min_latency']:.1f} ms")
        self.card_latency["items"]["Avg"].configure(text=f"{stats['avg_latency']:.1f} ms")
        self.card_latency["items"]["Max"].configure(text=f"{stats['max_latency']:.1f} ms")

        # Loss Card
        loss = stats["rolling_packet_loss_pct"]
        self.card_loss["val"].configure(text=f"{loss:.1f}%")
        self.card_loss["progress"].set(loss / 100.0)
        # Loss progress bar color based on gravity
        prog_color = COLOR_ONLINE if loss < 5 else COLOR_MODERATE if loss < 20 else COLOR_OFFLINE
        self.card_loss["progress"].configure(progress_color=prog_color)

        # Counters Card
        self.card_counters["items"]["Sent"].configure(text=str(stats["total_sent"]))
        self.card_counters["items"]["Success"].configure(text=str(stats["total_received"]))
        self.card_counters["items"]["Failed"].configure(text=str(stats["total_failed"]))

        # Time/Duration Card
        last_lat = stats["last_latency"]
        last_lat_str = f"{last_lat:.1f} ms" if last_lat is not None else "Timeout"
        self.card_duration["items"]["Last Response"].configure(
            text=last_lat_str,
            text_color=COLOR_OFFLINE if last_lat is None else ("gray10", "gray90")
        )
        self.card_duration["items"]["Duration"].configure(text=format_duration(stats["duration"]))

    def _clear_metrics_display(self):
        self.card_status["val"].configure(text="NO HOST", text_color="gray")
        for key in ["Min", "Avg", "Max"]:
            self.card_latency["items"][key].configure(text="0.0 ms")
        self.card_loss["val"].configure(text="0.0%")
        self.card_loss["progress"].set(0.0)
        for key in ["Sent", "Success", "Failed"]:
            self.card_counters["items"][key].configure(text="0")
        self.card_duration["items"]["Last Response"].configure(text="N/A", text_color=("gray10", "gray90"))
        self.card_duration["items"]["Duration"].configure(text="00:00:00")

    def _update_outages_display(self):
        # Clear outages container
        for child in self.outages_container.winfo_children():
            child.destroy()
            
        if not self.selected_monitor:
            return

        with self.selected_monitor.lock:
            # Build list: merge historic and ongoing
            outages = self.selected_monitor.outage_history.copy()
            if self.selected_monitor.current_outage:
                outages.append(self.selected_monitor.current_outage)

        # Sort outages: newest start time first
        outages.sort(key=lambda o: o.start_time, reverse=True)

        if not outages:
            lbl = ctk.CTkLabel(self.outages_container, text="No outages recorded.", font=ctk.CTkFont(size=12, slant="italic"))
            lbl.pack(pady=20)
            return

        for o in outages[:10]: # Display last 10 outages
            is_active = (o.end_time is None)
            dur = format_duration(o.duration_seconds) if not is_active else "Ongoing"
            time_str = o.start_time.strftime("%H:%M:%S")
            
            row = ctk.CTkFrame(self.outages_container, fg_color=("gray90", "gray30") if is_active else "transparent")
            row.pack(fill="x", pady=2, padx=5)

            status_indicator = "●"
            indicator_color = COLOR_OFFLINE if is_active else "gray"
            
            lbl_ind = ctk.CTkLabel(row, text=status_indicator, text_color=indicator_color, font=ctk.CTkFont(size=14))
            lbl_ind.pack(side="left", padx=5)

            lbl_time = ctk.CTkLabel(row, text=f"Started at {time_str}", font=ctk.CTkFont(size=11))
            lbl_time.pack(side="left", padx=5)

            lbl_dur = ctk.CTkLabel(
                row, 
                text=f"({dur})", 
                font=ctk.CTkFont(size=11, weight="bold" if is_active else "normal"),
                text_color=COLOR_OFFLINE if is_active else ("gray10", "gray90")
            )
            lbl_dur.pack(side="right", padx=10)

    def _update_noc_directory(self):
        """
        Refresh active status panel summarizing metrics of all monitored hosts.
        """
        for child in self.noc_container.winfo_children():
            child.destroy()
            
        if not self.monitors:
            lbl = ctk.CTkLabel(self.noc_container, text="Add a host to begin monitoring.", font=ctk.CTkFont(size=12, slant="italic"))
            lbl.pack(pady=20)
            return

        # Table headers
        header_frame = ctk.CTkFrame(self.noc_container, fg_color="transparent")
        header_frame.pack(fill="x", pady=2, padx=5)
        
        lbl_h = ctk.CTkLabel(header_frame, text="Host Target", font=ctk.CTkFont(size=11, weight="bold"), anchor="w", width=120)
        lbl_h.pack(side="left", padx=5)
        
        lbl_st = ctk.CTkLabel(header_frame, text="Status", font=ctk.CTkFont(size=11, weight="bold"), anchor="w", width=70)
        lbl_st.pack(side="left", padx=5)

        lbl_loss = ctk.CTkLabel(header_frame, text="Loss %", font=ctk.CTkFont(size=11, weight="bold"), anchor="e", width=50)
        lbl_loss.pack(side="right", padx=5)

        lbl_lat = ctk.CTkLabel(header_frame, text="Avg Lat", font=ctk.CTkFont(size=11, weight="bold"), anchor="e", width=70)
        lbl_lat.pack(side="right", padx=5)

        for monitor in self.monitors:
            stats = monitor.get_stats()
            state = stats["state"]
            color = COLOR_ONLINE if state == "Online" else COLOR_OFFLINE if state == "Offline" else COLOR_MODERATE
            
            row = ctk.CTkFrame(self.noc_container, fg_color=("gray95", "gray35") if self.selected_monitor and self.selected_monitor.host == monitor.host else "transparent", corner_radius=4)
            row.pack(fill="x", pady=2, padx=2)
            
            # Click row to select
            row.bind("<Button-1>", lambda e, h=monitor.host: self._select_host_from_noc(h))
            
            lbl_name = ctk.CTkLabel(row, text=monitor.host, font=ctk.CTkFont(size=11, weight="bold"), anchor="w", width=120)
            lbl_name.pack(side="left", padx=5, pady=2)
            lbl_name.bind("<Button-1>", lambda e, h=monitor.host: self._select_host_from_noc(h))

            lbl_status = ctk.CTkLabel(row, text=state.upper(), font=ctk.CTkFont(size=10, weight="bold"), text_color=color, anchor="w", width=70)
            lbl_status.pack(side="left", padx=5, pady=2)
            lbl_status.bind("<Button-1>", lambda e, h=monitor.host: self._select_host_from_noc(h))

            lbl_pct = ctk.CTkLabel(row, text=f"{stats['packet_loss_pct']:.1f}%", font=ctk.CTkFont(size=11), anchor="e", width=50)
            lbl_pct.pack(side="right", padx=5, pady=2)
            lbl_pct.bind("<Button-1>", lambda e, h=monitor.host: self._select_host_from_noc(h))

            lbl_avg = ctk.CTkLabel(row, text=f"{stats['avg_latency']:.1f}ms", font=ctk.CTkFont(size=11), anchor="e", width=70)
            lbl_avg.pack(side="right", padx=5, pady=2)
            lbl_avg.bind("<Button-1>", lambda e, h=monitor.host: self._select_host_from_noc(h))

    def _select_host_from_noc(self, host: str):
        self.host_var.set(host)
        self._on_host_selected(host)

    def _refresh_monitors_ui(self):
        hosts = [m.host for m in self.monitors]
        if hosts:
            self.host_menu.configure(values=hosts)
            if self.selected_monitor:
                self.host_var.set(self.selected_monitor.host)
            else:
                self.selected_monitor = self.monitors[0]
                self.host_var.set(self.selected_monitor.host)
            self.start_btn.configure(state="normal")
            self.pause_btn.configure(state="normal")
            self.stop_btn.configure(state="normal")
            self.remove_btn.configure(state="normal")
        else:
            self.host_menu.configure(values=["Select Host"])
            self.host_var.set("Select Host")
            self.start_btn.configure(state="disabled")
            self.pause_btn.configure(state="disabled")
            self.stop_btn.configure(state="disabled")
            self.remove_btn.configure(state="disabled")
            self._clear_metrics_display()

    def _poll_stats(self):
        """
        Periodic poll to update NOC directory status lists and duration numbers
        which change dynamically every second.
        """
        self._update_noc_directory()
        self._update_metrics_display()
        
        # Keep polling every 1 second (1000ms)
        self.after(1000, self._poll_stats)

    def update_settings(self, new_settings: dict):
        """
        Apply configuration settings immediately to all active monitors.
        """
        self.settings = new_settings
        
        interval = new_settings.get("ping_interval", 1.0)
        timeout = new_settings.get("timeout_ms", 2000)
        sample_size = new_settings.get("graph_sample_size", 100)
        
        for monitor in self.monitors:
            with monitor.lock:
                monitor.interval = interval
                monitor.timeout_ms = timeout
                monitor.sample_size = sample_size
                
        # Trigger redraw of graph
        if self.selected_monitor:
            with self.selected_monitor.lock:
                self.graph.update_graph(
                    self.selected_monitor.ping_history, 
                    sample_size
                )
