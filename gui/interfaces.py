import customtkinter as ctk
from core.interfaces import InterfaceMonitor

class InterfacesView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.monitor = InterfaceMonitor()

        # Page Title
        self.title_label = ctk.CTkLabel(
            self,
            text="Network Interfaces",
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=30, pady=(30, 20), sticky="w")

        # Scrollable container for adapters
        self.scroll_container = ctk.CTkScrollableFrame(self)
        self.scroll_container.grid(row=1, column=0, padx=30, pady=10, sticky="nsew")
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.cards = {}

        # Start dynamic periodic polling
        self.update_interfaces()
        self._poll_interfaces()

    def update_interfaces(self):
        """
        Refresh active interfaces and construct/update their UI cards.
        """
        ifaces = self.monitor.get_interfaces()
        
        # Track updated interface names to prune stale cards later
        active_ifaces = set()

        for idx, iface in enumerate(ifaces):
            name = iface["name"]
            active_ifaces.add(name)

            status_color = "#2ecc71" if iface["status"] == "Up" else "#ef4444"

            # Create new card if it doesn't exist
            if name not in self.cards:
                card = ctk.CTkFrame(self.scroll_container)
                card.grid(row=idx, column=0, padx=5, pady=8, sticky="ew")
                
                # Column configurations for card layout alignment
                card.grid_columnconfigure(1, weight=1)

                # Status dot indicator
                dot = ctk.CTkLabel(
                    card, 
                    text="●", 
                    font=ctk.CTkFont(size=18), 
                    text_color=status_color
                )
                dot.grid(row=0, column=0, padx=(15, 5), pady=10, sticky="w")

                # Interface Name
                name_lbl = ctk.CTkLabel(
                    card,
                    text=name,
                    font=ctk.CTkFont(family="Helvetica", size=15, weight="bold")
                )
                name_lbl.grid(row=0, column=1, padx=5, pady=10, sticky="w")

                # Status label
                status_lbl = ctk.CTkLabel(
                    card,
                    text=iface["status"].upper(),
                    font=ctk.CTkFont(family="Helvetica", size=10, weight="bold"),
                    text_color=status_color
                )
                status_lbl.grid(row=0, column=2, padx=(5, 15), pady=10, sticky="e")

                # Info section divider
                div = ctk.CTkFrame(card, height=1, fg_color=("gray80", "gray40"))
                div.grid(row=1, column=0, columnspan=3, padx=15, pady=2, sticky="ew")

                # Grid frame for attributes
                info_frame = ctk.CTkFrame(card, fg_color="transparent")
                info_frame.grid(row=2, column=0, columnspan=3, padx=15, pady=(5, 10), sticky="ew")
                info_frame.grid_columnconfigure((0, 1), weight=1)

                # Address labels
                ip_lbl = ctk.CTkLabel(info_frame, text=f"IP: {iface['ipv4']}", font=ctk.CTkFont(size=12))
                ip_lbl.grid(row=0, column=0, padx=5, pady=2, sticky="w")

                mac_lbl = ctk.CTkLabel(info_frame, text=f"MAC: {iface['mac']}", font=ctk.CTkFont(size=12))
                mac_lbl.grid(row=0, column=1, padx=5, pady=2, sticky="w")

                mask_lbl = ctk.CTkLabel(info_frame, text=f"Netmask: {iface['netmask']}", font=ctk.CTkFont(size=12))
                mask_lbl.grid(row=1, column=0, padx=5, pady=2, sticky="w")

                bc_lbl = ctk.CTkLabel(info_frame, text=f"Broadcast: {iface['broadcast']}", font=ctk.CTkFont(size=12))
                bc_lbl.grid(row=1, column=1, padx=5, pady=2, sticky="w")

                # Bytes Transferred
                bytes_lbl = ctk.CTkLabel(info_frame, text=iface["bytes_formatted"], font=ctk.CTkFont(size=12, slant="italic"))
                bytes_lbl.grid(row=2, column=0, padx=5, pady=(8, 2), sticky="w")

                # Speed Bandwidth
                speed_lbl = ctk.CTkLabel(info_frame, text=iface["speed_formatted"], font=ctk.CTkFont(size=12, weight="bold"))
                speed_lbl.grid(row=2, column=1, padx=5, pady=(8, 2), sticky="w")

                # Store card widgets reference
                self.cards[name] = {
                    "frame": card,
                    "dot": dot,
                    "status": status_lbl,
                    "ip": ip_lbl,
                    "mac": mac_lbl,
                    "mask": mask_lbl,
                    "broadcast": bc_lbl,
                    "bytes": bytes_lbl,
                    "speed": speed_lbl
                }
            else:
                # Update existing card labels
                widgets = self.cards[name]
                widgets["dot"].configure(text_color=status_color)
                widgets["status"].configure(text=iface["status"].upper(), text_color=status_color)
                widgets["ip"].configure(text=f"IP: {iface['ipv4']}")
                widgets["mac"].configure(text=f"MAC: {iface['mac']}")
                widgets["mask"].configure(text=f"Netmask: {iface['netmask']}")
                widgets["broadcast"].configure(text=f"Broadcast: {iface['broadcast']}")
                widgets["bytes"].configure(text=iface["bytes_formatted"])
                widgets["speed"].configure(text=iface["speed_formatted"])
                
                # Shift layout index
                widgets["frame"].grid(row=idx, column=0, padx=5, pady=8, sticky="ew")

        # Prune cards of interface adapters that are no longer available
        for name in list(self.cards.keys()):
            if name not in active_ifaces:
                self.cards[name]["frame"].destroy()
                del self.cards[name]

        self.scroll_container.grid_columnconfigure(0, weight=1)

    def _poll_interfaces(self):
        """
        Poll interface bandwidth stats periodically every 5 seconds.
        """
        self.update_interfaces()
        # Keep polling every 5000 ms (5 seconds)
        self.after(5000, self._poll_interfaces)
