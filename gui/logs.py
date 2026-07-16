import os
import customtkinter as ctk
from utils.constants import LOG_FILE
from utils.helpers import format_duration

class LogsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        # Layout: Grid with 2 rows (Top: Outages, Bottom: Application Logs)
        self.grid_rowconfigure(0, weight=1)  # Outages
        self.grid_rowconfigure(1, weight=1)  # Logs
        self.grid_columnconfigure(0, weight=1)

        # -------------------------------------------------------------
        # Section 1: Outage History
        # -------------------------------------------------------------
        self.outages_frame = ctk.CTkFrame(self)
        self.outages_frame.grid(row=0, column=0, padx=25, pady=(20, 10), sticky="nsew")
        
        self.outages_frame.grid_rowconfigure(1, weight=1)
        self.outages_frame.grid_columnconfigure(0, weight=1)

        self.outages_title = ctk.CTkLabel(
            self.outages_frame,
            text="Outage History Log",
            font=ctk.CTkFont(family="Helvetica", size=16, weight="bold")
        )
        self.outages_title.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="w")

        # Scrollable table container for outages
        self.outages_table_container = ctk.CTkScrollableFrame(self.outages_frame)
        self.outages_table_container.grid(row=1, column=0, padx=20, pady=(5, 15), sticky="nsew")
        
        # -------------------------------------------------------------
        # Section 2: Application Event Logs
        # -------------------------------------------------------------
        self.logs_frame = ctk.CTkFrame(self)
        self.logs_frame.grid(row=1, column=0, padx=25, pady=(10, 20), sticky="nsew")
        
        self.logs_frame.grid_rowconfigure(1, weight=1)
        self.logs_frame.grid_columnconfigure(0, weight=1)

        # Log control bar (Title + Refresh + Auto refresh toggle)
        self.log_control_bar = ctk.CTkFrame(self.logs_frame, fg_color="transparent")
        self.log_control_bar.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")
        
        self.logs_title = ctk.CTkLabel(
            self.log_control_bar,
            text="Application Event Logs",
            font=ctk.CTkFont(family="Helvetica", size=16, weight="bold")
        )
        self.logs_title.pack(side="left")

        self.refresh_btn = ctk.CTkButton(
            self.log_control_bar,
            text="Refresh Logs",
            width=100,
            height=26,
            command=self.refresh_logs
        )
        self.refresh_btn.pack(side="right", padx=10)

        self.auto_refresh_var = ctk.BooleanVar(value=True)
        self.auto_refresh_switch = ctk.CTkSwitch(
            self.log_control_bar,
            text="Auto Refresh",
            variable=self.auto_refresh_var,
            font=ctk.CTkFont(family="Helvetica", size=12)
        )
        self.auto_refresh_switch.pack(side="right")

        # Log Textbox (Console layout)
        self.log_textbox = ctk.CTkTextbox(
            self.logs_frame,
            font=ctk.CTkFont(family="Courier New", size=12),
            text_color="#f3f4f6",
            fg_color="#0f0f15",  # Very dark console background
            wrap="none"
        )
        self.log_textbox.grid(row=1, column=0, padx=20, pady=(5, 15), sticky="nsew")
        
        # Configure text coloring tags (underlying Tkinter text widget tags)
        self.log_textbox._textbox.tag_config("info", foreground="#60a5fa")   # Blue-ish Info
        self.log_textbox._textbox.tag_config("warn", foreground="#f59e0b")   # Amber Warning
        self.log_textbox._textbox.tag_config("error", foreground="#ef4444")  # Red Error
        self.log_textbox._textbox.tag_config("debug", foreground="#9ca3af")  # Gray Debug

        # List of monitors to gather outages from
        self.monitors = []
        
        # Start auto-update poll
        self._poll_logs()

    def set_monitors(self, monitors_list: list):
        """
        Bind active monitor workers to display their cumulative outage histories.
        """
        self.monitors = monitors_list
        self.update_outages()

    def update_outages(self):
        """
        Gather outage occurrences from all monitors and render them in a grid.
        """
        # Clear previous rows
        for child in self.outages_table_container.winfo_children():
            child.destroy()

        # Build table headers
        headers = ["Host", "Outage Start Time", "Outage End Time", "Outage Duration"]
        for col_idx, h in enumerate(headers):
            lbl = ctk.CTkLabel(
                self.outages_table_container,
                text=h,
                font=ctk.CTkFont(family="Helvetica", size=13, weight="bold"),
                anchor="w",
                text_color=("gray20", "gray80")
            )
            lbl.grid(row=0, column=col_idx, padx=10, pady=5, sticky="ew")
        
        # Configure grid column weights
        self.outages_table_container.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Collect all outages
        all_outages = []
        for monitor in self.monitors:
            with monitor.lock:
                # Active/ongoing outage
                if monitor.current_outage:
                    all_outages.append((monitor.current_outage, True))
                # Historic outages
                for outage in monitor.outage_history:
                    all_outages.append((outage, False))

        # Sort outages: newest start time first
        all_outages.sort(key=lambda x: x[0].start_time, reverse=True)

        if not all_outages:
            no_data_lbl = ctk.CTkLabel(
                self.outages_table_container,
                text="No outage events recorded.",
                font=ctk.CTkFont(family="Helvetica", size=13, slant="italic")
            )
            no_data_lbl.grid(row=1, column=0, columnspan=4, pady=20)
            return

        for idx, (outage, is_ongoing) in enumerate(all_outages, start=1):
            row_bg = ("#f3f4f6", "#2c2c3e") if idx % 2 == 0 else "transparent"
            row_frame = ctk.CTkFrame(self.outages_table_container, fg_color=row_bg, corner_radius=4)
            row_frame.grid(row=idx, column=0, columnspan=4, sticky="ew", pady=2)
            row_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

            # Host Label
            h_lbl = ctk.CTkLabel(row_frame, text=outage.host, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12))
            h_lbl.grid(row=0, column=0, padx=10, pady=4, sticky="ew")

            # Start Time
            start_str = outage.start_time.strftime("%Y-%m-%d %H:%M:%S")
            s_lbl = ctk.CTkLabel(row_frame, text=start_str, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12))
            s_lbl.grid(row=0, column=1, padx=10, pady=4, sticky="ew")

            # End Time
            if is_ongoing:
                end_str = "Ongoing"
                e_lbl = ctk.CTkLabel(row_frame, text=end_str, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12, weight="bold"), text_color="#ef4444")
            else:
                end_str = outage.end_time.strftime("%Y-%m-%d %H:%M:%S") if outage.end_time else "N/A"
                e_lbl = ctk.CTkLabel(row_frame, text=end_str, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12))
            e_lbl.grid(row=0, column=2, padx=10, pady=4, sticky="ew")

            # Duration
            if is_ongoing:
                dur_str = "Ongoing"
                d_lbl = ctk.CTkLabel(row_frame, text=dur_str, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12, weight="bold"), text_color="#ef4444")
            else:
                dur_str = format_duration(outage.duration_seconds)
                d_lbl = ctk.CTkLabel(row_frame, text=dur_str, anchor="w", font=ctk.CTkFont(family="Helvetica", size=12))
            d_lbl.grid(row=0, column=3, padx=10, pady=4, sticky="ew")

    def refresh_logs(self):
        """
        Read the last 150 lines from the log file and load them into the textbox.
        """
        if not os.path.exists(LOG_FILE):
            self.log_textbox.configure(state="normal")
            self.log_textbox.delete("1.0", "end")
            self.log_textbox.insert("end", "Log file does not exist yet. Launch monitoring to trigger logs.")
            self.log_textbox.configure(state="disabled")
            return

        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                # Read last 150 lines to prevent memory bloating
                lines = f.readlines()[-150:]

            self.log_textbox.configure(state="normal")
            self.log_textbox.delete("1.0", "end")

            for line in lines:
                tag = "info"
                line_lower = line.lower()
                
                # Determine log levels for console coloring
                if "[error]" in line_lower:
                    tag = "error"
                elif "[warning]" in line_lower:
                    tag = "warn"
                elif "[debug]" in line_lower:
                    tag = "debug"
                    
                # Insert line and assign tag
                start_index = self.log_textbox.index("end-1c")
                self.log_textbox.insert("end", line)
                end_index = self.log_textbox.index("end-1c")
                self.log_textbox._textbox.tag_add(tag, start_index, end_index)

            # Auto-scroll to the bottom of the log output
            self.log_textbox.see("end")
            self.log_textbox.configure(state="disabled")
            
        except Exception as e:
            self.log_textbox.configure(state="normal")
            self.log_textbox.insert("end", f"\nError loading log files: {e}\n")
            self.log_textbox.configure(state="disabled")

    def _poll_logs(self):
        """
        Periodically refreshes the text boxes if auto refresh is ticked.
        """
        if self.auto_refresh_var.get():
            self.refresh_logs()
            self.update_outages()

        # Poll again in 3 seconds (3000ms)
        self.after(3000, self._poll_logs)
