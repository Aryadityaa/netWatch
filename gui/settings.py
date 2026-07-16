import customtkinter as ctk
from utils.helpers import SettingsManager

class SettingsView(ctk.CTkFrame):
    def __init__(self, parent, on_save_callback=None):
        super().__init__(parent, fg_color="transparent")
        self.on_save = on_save_callback

        # Load active settings
        self.settings = SettingsManager.load()

        # Page Title
        self.title_label = ctk.CTkLabel(
            self,
            text="Settings",
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, columnspan=2, padx=30, pady=(30, 20), sticky="w")

        # Create settings frame
        self.settings_frame = ctk.CTkScrollableFrame(self, width=500, height=400)
        self.settings_frame.grid(row=1, column=0, columnspan=2, padx=30, pady=10, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_settings_form()

    def _build_settings_form(self):
        # 1. Theme Configuration
        self.theme_label = ctk.CTkLabel(
            self.settings_frame,
            text="Application Theme:",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.theme_label.grid(row=0, column=0, padx=20, pady=15, sticky="w")
        
        self.theme_var = ctk.StringVar(value=self.settings.get("theme", "Dark"))
        self.theme_menu = ctk.CTkOptionMenu(
            self.settings_frame,
            values=["Dark", "Light", "System"],
            variable=self.theme_var,
            command=self._change_theme_instantly
        )
        self.theme_menu.grid(row=0, column=1, padx=20, pady=15, sticky="e")

        # 2. Ping Interval Configuration
        self.interval_label = ctk.CTkLabel(
            self.settings_frame,
            text="Ping Interval (seconds):",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.interval_label.grid(row=1, column=0, padx=20, pady=15, sticky="w")
        
        self.interval_var = ctk.DoubleVar(value=self.settings.get("ping_interval", 1.0))
        # Label to show slider value
        self.interval_val_label = ctk.CTkLabel(
            self.settings_frame,
            text=f"{self.interval_var.get():.1f} s",
            font=ctk.CTkFont(family="Helvetica", size=12)
        )
        self.interval_val_label.grid(row=1, column=1, padx=(0, 180), pady=15, sticky="e")
        
        self.interval_slider = ctk.CTkSlider(
            self.settings_frame,
            from_=0.5,
            to=10.0,
            number_of_steps=19,
            variable=self.interval_var,
            command=self._update_slider_label,
            width=150
        )
        self.interval_slider.grid(row=1, column=1, padx=20, pady=15, sticky="e")

        # 3. Timeout Configuration
        self.timeout_label = ctk.CTkLabel(
            self.settings_frame,
            text="Ping Timeout (ms):",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.timeout_label.grid(row=2, column=0, padx=20, pady=15, sticky="w")
        
        self.timeout_var = ctk.StringVar(value=str(self.settings.get("timeout_ms", 2000)))
        self.timeout_menu = ctk.CTkOptionMenu(
            self.settings_frame,
            values=["500", "1000", "2000", "3000", "5000"],
            variable=self.timeout_var
        )
        self.timeout_menu.grid(row=2, column=1, padx=20, pady=15, sticky="e")

        # 4. Graph Sample Size Configuration
        self.sample_label = ctk.CTkLabel(
            self.settings_frame,
            text="Graph Sample Size:",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.sample_label.grid(row=3, column=0, padx=20, pady=15, sticky="w")
        
        self.sample_var = ctk.StringVar(value=str(self.settings.get("graph_sample_size", 100)))
        self.sample_menu = ctk.CTkOptionMenu(
            self.settings_frame,
            values=["50", "100", "150", "200", "300"],
            variable=self.sample_var
        )
        self.sample_menu.grid(row=3, column=1, padx=20, pady=15, sticky="e")

        # 5. Auto Save Logs Checkbox
        self.auto_save_label = ctk.CTkLabel(
            self.settings_frame,
            text="Auto Save History Logs:",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.auto_save_label.grid(row=4, column=0, padx=20, pady=15, sticky="w")
        
        self.auto_save_var = ctk.BooleanVar(value=self.settings.get("auto_save_logs", True))
        self.auto_save_switch = ctk.CTkSwitch(
            self.settings_frame,
            text="",
            variable=self.auto_save_var
        )
        self.auto_save_switch.grid(row=4, column=1, padx=20, pady=15, sticky="e")

        # 6. Notification Sounds Checkbox
        self.sounds_label = ctk.CTkLabel(
            self.settings_frame,
            text="Enable Sound Alerts:",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold")
        )
        self.sounds_label.grid(row=5, column=0, padx=20, pady=15, sticky="w")
        
        self.sounds_var = ctk.BooleanVar(value=self.settings.get("notification_sounds", True))
        self.sounds_switch = ctk.CTkSwitch(
            self.settings_frame,
            text="",
            variable=self.sounds_var
        )
        self.sounds_switch.grid(row=5, column=1, padx=20, pady=15, sticky="e")

        # 7. Action Buttons (Save / Defaults)
        self.save_btn = ctk.CTkButton(
            self,
            text="Save Settings",
            font=ctk.CTkFont(family="Helvetica", size=14, weight="bold"),
            command=self.save_settings,
            height=40,
            width=150
        )
        self.save_btn.grid(row=2, column=0, padx=(30, 10), pady=20, sticky="w")

        self.defaults_btn = ctk.CTkButton(
            self,
            text="Restore Defaults",
            font=ctk.CTkFont(family="Helvetica", size=14),
            fg_color="transparent",
            text_color=("#3b82f6", "#60a5fa"),
            hover_color=("gray80", "gray20"),
            border_width=1,
            border_color=("#3b82f6", "#60a5fa"),
            command=self.restore_defaults,
            height=40,
            width=150
        )
        self.defaults_btn.grid(row=2, column=1, padx=(10, 30), pady=20, sticky="w")

    def _update_slider_label(self, val):
        self.interval_val_label.configure(text=f"{val:.1f} s")

    def _change_theme_instantly(self, val):
        ctk.set_appearance_mode(val)

    def save_settings(self):
        new_settings = {
            "ping_interval": float(self.interval_var.get()),
            "timeout_ms": int(self.timeout_var.get()),
            "graph_sample_size": int(self.sample_var.get()),
            "theme": self.theme_var.get(),
            "auto_save_logs": bool(self.auto_save_var.get()),
            "notification_sounds": bool(self.sounds_var.get())
        }
        
        # Save to JSON settings file
        SettingsManager.save(new_settings)
        
        # Apply theme configuration
        ctk.set_appearance_mode(new_settings["theme"])
        
        # Fire callback if registered (allows App class to update monitors)
        if self.on_save:
            self.on_save(new_settings)

    def restore_defaults(self):
        # Reset visual state variables
        defaults = SettingsManager.DEFAULTS
        
        self.theme_var.set(defaults["theme"])
        self.interval_var.set(defaults["ping_interval"])
        self.interval_val_label.configure(text=f"{defaults['ping_interval']:.1f} s")
        self.timeout_var.set(str(defaults["timeout_ms"]))
        self.sample_var.set(str(defaults["graph_sample_size"]))
        self.auto_save_var.set(defaults["auto_save_logs"])
        self.sounds_var.set(defaults["notification_sounds"])
        
        # Apply theme instantly
        ctk.set_appearance_mode(defaults["theme"])
        
        # Save reset values
        self.save_settings()
