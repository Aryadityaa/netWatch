import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

from utils.constants import (
    LATENCY_GOOD,
    LATENCY_MODERATE,
    COLOR_ONLINE,
    COLOR_MODERATE,
    COLOR_OFFLINE
)

class LiveGraph(ctk.CTkFrame):
    def __init__(self, parent, theme="Dark"):
        super().__init__(parent, fg_color="transparent")
        
        # Create matplotlib figure and axis
        # Use tight layout to prevent padding issues
        self.fig, self.ax = plt.subplots(figsize=(6, 3), dpi=100)
        self.fig.patch.set_facecolor("#222230" if theme == "Dark" else "#ffffff")
        
        # Configure canvas
        self.canvas = FigureCanvasTkAgg(self.fig, self)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.theme = theme
        self.setup_axes()

    def setup_axes(self):
        """
        Configure visual aesthetics for grid, colors, and borders of the chart.
        """
        mode = ctk.get_appearance_mode()
        is_dark = (mode == "Dark")
        
        bg_color = "#222230" if is_dark else "#ffffff"
        text_color = "#ffffff" if is_dark else "#000000"
        grid_color = "#3a3a4e" if is_dark else "#e5e7eb"
        spine_color = "#4b5563" if is_dark else "#d1d5db"

        self.fig.patch.set_facecolor(bg_color)
        self.ax.set_facecolor(bg_color)
        
        # Clear existing elements
        self.ax.clear()
        self.ax.grid(True, color=grid_color, linestyle="--", linewidth=0.5)
        
        # Configure axis titles and labels
        self.ax.set_ylabel("Latency (ms)", color=text_color, fontname="Helvetica", fontsize=10)
        self.ax.tick_params(colors=text_color, labelsize=8)
        
        # Spine configurations (borders)
        for spine in self.ax.spines.values():
            spine.set_color(spine_color)
            
        self.ax.set_title("Ping Latency Over Time", color=text_color, fontname="Helvetica", fontsize=11, weight="bold")

    def update_graph(self, ping_history: list, max_samples: int = 100):
        """
        Update graph contents with the latest ping samples.
        """
        self.setup_axes()
        
        if not ping_history:
            self.canvas.draw_idle()
            return

        # Fetch last N samples
        samples = list(ping_history)[-max_samples:]
        
        times = [r.timestamp for r in samples]
        latencies = [r.latency_ms for r in samples]
        statuses = [r.status for r in samples]

        # Draw background horizontal bands representing latency quality regions
        # Max y value determines shading upper boundary
        max_y = max([l for l in latencies if l is not None] + [250.0]) * 1.15
        
        self.ax.axhspan(0, LATENCY_GOOD, color="#2ecc71", alpha=0.08, label="Good")
        self.ax.axhspan(LATENCY_GOOD, LATENCY_MODERATE, color="#f1c40f", alpha=0.08, label="Moderate")
        self.ax.axhspan(LATENCY_MODERATE, max_y, color="#e74c3c", alpha=0.06, label="High")

        # Split data for plotting
        valid_times = []
        valid_lats = []
        lost_times = []
        lost_y = [] # Represented near top of the graph

        # Draw a connecting line between successful ping points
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
                # Plot lost packets slightly above max latency or near top
                lost_y.append(max_y * 0.9)
                # Break line connection on packet loss
                if line_times:
                    # Plot current segment
                    self.ax.plot(line_times, line_lats, color="#6b7280", alpha=0.5, linewidth=1.5)
                    line_times = []
                    line_lats = []

        # Plot remaining segment
        if line_times:
            self.ax.plot(line_times, line_lats, color="#6b7280", alpha=0.5, linewidth=1.5)

        # Plot individual latency markers colored by threshold
        for t, l in zip(valid_times, valid_lats):
            if l < LATENCY_GOOD:
                c = COLOR_ONLINE
            elif l < LATENCY_MODERATE:
                c = COLOR_MODERATE
            else:
                c = COLOR_OFFLINE
            self.ax.scatter(t, l, color=c, s=20, zorder=5)

        # Plot packet loss events as red 'X' markers
        if lost_times:
            self.ax.scatter(lost_times, lost_y, color=COLOR_OFFLINE, marker="x", s=35, linewidths=1.5, zorder=6, label="Lost Packet")

        # Format X-axis timestamps beautifully (e.g. HH:MM:SS)
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
        self.fig.autofmt_xdate(bottom=0.2, rotation=30)
        
        # Set bounds
        self.ax.set_ylim(0, max_y)
        if times:
            self.ax.set_xlim(times[0], times[-1])

        # Redraw canvas
        self.canvas.draw_idle()
