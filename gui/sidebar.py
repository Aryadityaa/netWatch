import customtkinter as ctk
from utils.constants import APP_NAME, APP_VERSION

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_navigate_callback, current_theme="Dark"):
        super().__init__(parent, corner_radius=0, width=200)
        self.on_navigate = on_navigate_callback
        
        # Configure grid layout for sidebar
        self.grid_rowconfigure(7, weight=1) # Spacer row
        
        # Application Title / Logo area
        self.logo_label = ctk.CTkLabel(
            self, 
            text=APP_NAME, 
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # Subtitle
        self.subtitle_label = ctk.CTkLabel(
            self, 
            text="Network Monitor", 
            font=ctk.CTkFont(family="Helvetica", size=12, slant="italic"),
            text_color="gray"
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Sidebar Buttons
        self.buttons = {}
        nav_items = [
            ("Dashboard", "dashboard"),
            ("Interfaces", "interfaces"),
            ("Logs & Outages", "logs"),
            ("Reports & Export", "reports"),
            ("Settings", "settings"),
        ]
        
        for idx, (label, name) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(
                self,
                text=label,
                font=ctk.CTkFont(family="Helvetica", size=14),
                anchor="w",
                height=40,
                corner_radius=8,
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                command=lambda n=name: self._navigate_to(n)
            )
            btn.grid(row=idx, column=0, padx=15, pady=5, sticky="ew")
            self.buttons[name] = btn
            
        # Version and About info at the bottom
        self.version_label = ctk.CTkLabel(
            self,
            text=f"v{APP_VERSION}",
            font=ctk.CTkFont(family="Helvetica", size=10),
            text_color="gray"
        )
        self.version_label.grid(row=8, column=0, padx=20, pady=(10, 5), sticky="w")
        
        self.about_btn = ctk.CTkButton(
            self,
            text="About NetWatch",
            font=ctk.CTkFont(family="Helvetica", size=10, underline=True),
            fg_color="transparent",
            text_color="gray",
            hover=False,
            width=100,
            command=self._show_about
        )
        self.about_btn.grid(row=9, column=0, padx=10, pady=(0, 15), sticky="w")

        # Set default selection
        self.active_view = None

    def select_item(self, view_name: str):
        """
        Visually select a navigation button.
        """
        self.active_view = view_name
        for name, btn in self.buttons.items():
            if name == view_name:
                # Highlight active button
                btn.configure(
                    fg_color=("#3b82f6", "#1d4ed8"),  # Blue color
                    text_color="white",
                    hover_color=("#2563eb", "#1e40af")
                )
            else:
                # Reset inactive buttons
                btn.configure(
                    fg_color="transparent",
                    text_color=("gray10", "gray90"),
                    hover_color=("gray70", "gray30")
                )

    def _navigate_to(self, view_name: str):
        """
        Handle button click navigation.
        """
        if self.active_view != view_name:
            self.select_item(view_name)
            self.on_navigate(view_name)

    def _show_about(self):
        """
        Display a small About popup dialog.
        """
        dialog = ctk.CTkToplevel(self)
        dialog.title("About NetWatch")
        dialog.geometry("350x220")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel()) # Keep on top of main window
        dialog.grab_set() # Modal dialog
        
        # Center the dialog relative to parent
        parent_x = self.winfo_toplevel().winfo_x()
        parent_y = self.winfo_toplevel().winfo_y()
        parent_w = self.winfo_toplevel().winfo_width()
        parent_h = self.winfo_toplevel().winfo_height()
        dialog.geometry(f"+{parent_x + (parent_w - 350) // 2}+{parent_y + (parent_h - 220) // 2}")

        title = ctk.CTkLabel(
            dialog,
            text=APP_NAME,
            font=ctk.CTkFont(family="Helvetica", size=20, weight="bold")
        )
        title.pack(pady=(20, 5))
        
        version = ctk.CTkLabel(
            dialog,
            text=f"Version {APP_VERSION}",
            font=ctk.CTkFont(family="Helvetica", size=12)
        )
        version.pack(pady=5)
        
        desc = ctk.CTkLabel(
            dialog,
            text="A professional, modern real-time network latency\nand host monitoring diagnostic tool.",
            font=ctk.CTkFont(family="Helvetica", size=12),
            justify="center"
        )
        desc.pack(pady=10)
        
        close_btn = ctk.CTkButton(
            dialog,
            text="Close",
            width=100,
            command=dialog.destroy
        )
        close_btn.pack(pady=(10, 15))
