import os
import customtkinter as ctk
from core import exporter
from utils.constants import EXPORT_DIR

class ReportsView(ctk.CTkFrame):
    def __init__(self, parent, monitors_list=None):
        super().__init__(parent, fg_color="transparent")
        self.monitors = monitors_list or []

        # Title
        self.title_label = ctk.CTkLabel(
            self,
            text="Reports & Exports",
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, columnspan=2, padx=30, pady=(30, 20), sticky="w")

        # Configuration Container
        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, padx=30, pady=10, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Host selection dropdown
        self.host_lbl = ctk.CTkLabel(
            self.container,
            text="Select Host Target:",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.host_lbl.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        self.host_var = ctk.StringVar(value="No hosts active")
        self.host_menu = ctk.CTkOptionMenu(
            self.container,
            variable=self.host_var,
            values=["No hosts active"],
            width=200
        )
        self.host_menu.grid(row=0, column=1, padx=20, pady=(20, 10), sticky="e")

        # Export actions section divider
        self.div = ctk.CTkFrame(self.container, height=1, fg_color=("gray80", "gray40"))
        self.div.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="ew")

        # Grid of exports
        self.exports_grid = ctk.CTkFrame(self.container, fg_color="transparent")
        self.exports_grid.grid(row=2, column=0, columnspan=2, padx=10, pady=10, sticky="ew")
        self.exports_grid.grid_columnconfigure((0, 1), weight=1)

        # Export buttons
        self.pdf_btn = ctk.CTkButton(
            self.exports_grid,
            text="Export Diagnostic Report (PDF)",
            height=45,
            command=self.export_pdf,
            font=ctk.CTkFont(family="Helvetica", size=13, weight="bold")
        )
        self.pdf_btn.grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        self.graph_btn = ctk.CTkButton(
            self.exports_grid,
            text="Export Latency Graph (PNG)",
            height=45,
            command=self.export_graph,
            font=ctk.CTkFont(family="Helvetica", size=13)
        )
        self.graph_btn.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        self.ping_csv_btn = ctk.CTkButton(
            self.exports_grid,
            text="Export Ping History (CSV)",
            height=45,
            command=self.export_ping_csv,
            font=ctk.CTkFont(family="Helvetica", size=13)
        )
        self.ping_csv_btn.grid(row=1, column=0, padx=10, pady=10, sticky="ew")

        self.outage_csv_btn = ctk.CTkButton(
            self.exports_grid,
            text="Export Outage Log (CSV)",
            height=45,
            command=self.export_outage_csv,
            font=ctk.CTkFont(family="Helvetica", size=13)
        )
        self.outage_csv_btn.grid(row=1, column=1, padx=10, pady=10, sticky="ew")

        # Export outcome message label
        self.status_lbl = ctk.CTkLabel(
            self.container,
            text="",
            font=ctk.CTkFont(family="Helvetica", size=12, slant="italic"),
            text_color="gray"
        )
        self.status_lbl.grid(row=3, column=0, columnspan=2, padx=20, pady=10)

        # Open directory shortcut
        self.open_dir_btn = ctk.CTkButton(
            self.container,
            text="Open Exports Folder in Explorer",
            fg_color="transparent",
            border_width=1,
            border_color=("#3b82f6", "#60a5fa"),
            text_color=("#3b82f6", "#60a5fa"),
            hover_color=("gray85", "gray20"),
            height=35,
            command=self.open_exports_folder
        )
        self.open_dir_btn.grid(row=4, column=0, columnspan=2, padx=20, pady=(10, 20))

        self.update_monitors(self.monitors)

    def update_monitors(self, monitors_list: list):
        """
        Refresh the host option list when hosts are added or modified.
        """
        self.monitors = monitors_list
        hosts = [m.host for m in self.monitors]
        if hosts:
            self.host_menu.configure(values=hosts)
            if self.host_var.get() not in hosts:
                self.host_var.set(hosts[0])
            self.pdf_btn.configure(state="normal")
            self.graph_btn.configure(state="normal")
            self.ping_csv_btn.configure(state="normal")
            self.outage_csv_btn.configure(state="normal")
        else:
            self.host_menu.configure(values=["No hosts active"])
            self.host_var.set("No hosts active")
            self.pdf_btn.configure(state="disabled")
            self.graph_btn.configure(state="disabled")
            self.ping_csv_btn.configure(state="disabled")
            self.outage_csv_btn.configure(state="disabled")

    def get_selected_monitor(self):
        selected_host = self.host_var.get()
        for m in self.monitors:
            if m.host == selected_host:
                return m
        return None

    def export_pdf(self):
        monitor = self.get_selected_monitor()
        if not monitor:
            return
            
        # We need the graph's figure to embed it
        # Since the graph might belong to the dashboard view, we will construct a temporary figure from history if we don't have a direct reference.
        # But wait! We can pass the main application's active graph to export_pdf, or construct a quick figure using history inside a helper!
        # Generating a clean figure locally from monitor history is extremely robust and self-contained!
        # Let's import matplotlib.pyplot, create a quick 6x3 figure, plot the points, and pass it to exporter! This is brilliant.
        try:
            fig = self._create_temp_figure(monitor)
            stats = monitor.get_stats()
            outages = monitor.outage_history.copy()
            pings = list(monitor.ping_history)
            
            path = exporter.export_pdf_report(monitor.host, stats, outages, pings, fig)
            self.status_lbl.configure(text=f"Report exported: {os.path.basename(path)}", text_color="#2ecc71")
        except Exception as e:
            self.status_lbl.configure(text=f"Export failed: {e}", text_color="#e74c3c")

    def export_graph(self):
        monitor = self.get_selected_monitor()
        if not monitor:
            return
            
        try:
            fig = self._create_temp_figure(monitor)
            path = exporter.export_graph_to_png(fig, monitor.host)
            self.status_lbl.configure(text=f"Graph image saved: {os.path.basename(path)}", text_color="#2ecc71")
        except Exception as e:
            self.status_lbl.configure(text=f"Export failed: {e}", text_color="#e74c3c")

    def export_ping_csv(self):
        monitor = self.get_selected_monitor()
        if not monitor:
            return
            
        try:
            pings = list(monitor.ping_history)
            path = exporter.export_ping_history_to_csv(monitor.host, pings)
            self.status_lbl.configure(text=f"Ping history CSV saved: {os.path.basename(path)}", text_color="#2ecc71")
        except Exception as e:
            self.status_lbl.configure(text=f"Export failed: {e}", text_color="#e74c3c")

    def export_outage_csv(self):
        monitor = self.get_selected_monitor()
        if not monitor:
            return
            
        try:
            outages = monitor.outage_history.copy()
            path = exporter.export_outage_history_to_csv(monitor.host, outages)
            self.status_lbl.configure(text=f"Outages CSV saved: {os.path.basename(path)}", text_color="#2ecc71")
        except Exception as e:
            self.status_lbl.configure(text=f"Export failed: {e}", text_color="#e74c3c")

    def open_exports_folder(self):
        if not os.path.exists(EXPORT_DIR):
            os.makedirs(EXPORT_DIR, exist_ok=True)
        try:
            os.startfile(EXPORT_DIR)
        except Exception as e:
            self.status_lbl.configure(text=f"Could not open directory: {e}", text_color="#e74c3c")

    def _create_temp_figure(self, monitor):
        """
        Construct a standalone matplotlib figure from monitor history for exporting reports.
        """
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
        
        fig, ax = plt.subplots(figsize=(6, 3), dpi=150)
        samples = list(monitor.ping_history)[-100:]
        
        if not samples:
            ax.text(0.5, 0.5, "No data samples recorded", ha='center', va='center')
            return fig
            
        times = [r.timestamp for r in samples]
        latencies = [r.latency_ms for r in samples]
        statuses = [r.status for r in samples]
        
        # Determine max height
        max_y = max([l for l in latencies if l is not None] + [250.0]) * 1.15
        
        # Color bands
        ax.axhspan(0, 50.0, color="#2ecc71", alpha=0.08)
        ax.axhspan(50.0, 150.0, color="#f1c40f", alpha=0.08)
        ax.axhspan(150.0, max_y, color="#e74c3c", alpha=0.06)

        valid_times = []
        valid_lats = []
        lost_times = []
        lost_y = []
        line_times = []
        line_lats = []

        for t, l, s in zip(times, latencies, statuses):
            if s:
                valid_times.append(t)
                valid_lats.append(l)
                line_times.append(t)
                line_lats.append(l)
            else:
                lost_times.append(t)
                lost_y.append(max_y * 0.9)
                if line_times:
                    ax.plot(line_times, line_lats, color="#6b7280", alpha=0.5, linewidth=1.5)
                    line_times = []
                    line_lats = []

        if line_times:
            ax.plot(line_times, line_lats, color="#6b7280", alpha=0.5, linewidth=1.5)

        for t, l in zip(valid_times, valid_lats):
            c = "#2ecc71" if l < 50.0 else "#f1c40f" if l < 150.0 else "#e74c3c"
            ax.scatter(t, l, color=c, s=15, zorder=5)

        if lost_times:
            ax.scatter(lost_times, lost_y, color="#e74c3c", marker="x", s=25, linewidths=1.5, zorder=6)

        ax.grid(True, color="#d1d5db", linestyle="--", linewidth=0.5)
        ax.set_ylabel("Latency (ms)", fontsize=9)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
        fig.autofmt_xdate(bottom=0.2, rotation=30)
        ax.set_ylim(0, max_y)
        ax.set_xlim(times[0], times[-1])
        ax.set_title(f"NetWatch Diagnostics - {monitor.host}", fontsize=10, weight="bold")
        
        return fig
