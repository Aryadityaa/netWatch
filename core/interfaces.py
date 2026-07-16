import logging
import socket
import time
import psutil

logger = logging.getLogger("NetWatch")

class InterfaceMonitor:
    def __init__(self):
        # Store previous bytes counters and timestamp to compute speeds
        # Format: { interface_name: (bytes_sent, bytes_recv, timestamp) }
        self.prev_io = {}

    def get_interfaces(self) -> list[dict]:
        """
        Retrieve a list of active network interfaces and their current stats,
        including upload and download speeds.
        """
        interfaces_info = []
        
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            io_counters = psutil.net_io_counters(pernic=True)
            current_time = time.time()
            
            # AF_LINK represents MAC address on Windows/Linux
            af_link = getattr(psutil, "AF_LINK", -1)
            if af_link == -1:
                af_link = getattr(socket, "AF_LINK", -1)

            for iface_name, iface_addrs in addrs.items():
                # Skip interfaces that are not active/up (if we can detect it)
                is_up = True
                if iface_name in stats:
                    is_up = stats[iface_name].isup
                
                # We only want interfaces that are UP or have IO counters
                if not is_up and iface_name not in io_counters:
                    continue

                ipv4 = "N/A"
                netmask = "N/A"
                broadcast = "N/A"
                mac = "N/A"

                for addr in iface_addrs:
                    # IPv4 address
                    if addr.family == socket.AF_INET:
                        ipv4 = addr.address or "N/A"
                        netmask = addr.netmask or "N/A"
                        broadcast = addr.broadcast or "N/A"
                    # MAC address
                    elif addr.family == af_link or (addr.family not in (socket.AF_INET, getattr(socket, "AF_INET6", -1)) and ":" in getattr(addr, "address", "")):
                        mac = addr.address or "N/A"
                    elif addr.family not in (socket.AF_INET, getattr(socket, "AF_INET6", -1)) and "-" in getattr(addr, "address", ""):
                        mac = addr.address or "N/A"

                # Get IO counters
                bytes_sent = 0
                bytes_recv = 0
                upload_speed = 0.0  # bytes/sec
                download_speed = 0.0  # bytes/sec

                if iface_name in io_counters:
                    io = io_counters[iface_name]
                    bytes_sent = io.bytes_sent
                    bytes_recv = io.bytes_recv

                    # Calculate speed if we have previous data
                    if iface_name in self.prev_io:
                        prev_sent, prev_recv, prev_time = self.prev_io[iface_name]
                        time_delta = current_time - prev_time
                        if time_delta > 0:
                            # Avoid negative numbers if counters reset
                            upload_speed = max(0.0, (bytes_sent - prev_sent) / time_delta)
                            download_speed = max(0.0, (bytes_recv - prev_recv) / time_delta)

                    # Update history
                    self.prev_io[iface_name] = (bytes_sent, bytes_recv, current_time)
                else:
                    # Initialize history if not present
                    self.prev_io[iface_name] = (0, 0, current_time)

                interfaces_info.append({
                    "name": iface_name,
                    "status": "Up" if is_up else "Down",
                    "ipv4": ipv4,
                    "mac": mac.replace("-", ":").upper() if mac != "N/A" else "N/A",
                    "netmask": netmask,
                    "broadcast": broadcast,
                    "bytes_sent": bytes_sent,
                    "bytes_recv": bytes_recv,
                    "upload_speed": upload_speed,     # bytes/sec
                    "download_speed": download_speed, # bytes/sec
                    "speed_formatted": self.format_speed(upload_speed, download_speed),
                    "bytes_formatted": self.format_bytes(bytes_sent, bytes_recv)
                })

        except Exception as e:
            logger.error(f"Error fetching network interfaces: {e}")

        # Sort interfaces: put active UP ones with IP addresses at the top
        interfaces_info.sort(key=lambda x: (x["status"] == "Up", x["ipv4"] != "N/A"), reverse=True)
        return interfaces_info

    @staticmethod
    def format_speed(upload_bytes_sec: float, download_bytes_sec: float) -> str:
        """
        Format upload and download speeds into human readable format like 'U: 12.3 KB/s | D: 1.2 MB/s'.
        """
        def _format(b_sec):
            if b_sec < 1024:
                return f"{b_sec:.0f} B/s"
            elif b_sec < 1024 * 1024:
                return f"{b_sec / 1024:.1f} KB/s"
            elif b_sec < 1024 * 1024 * 1024:
                return f"{b_sec / (1024 * 1024):.1f} MB/s"
            else:
                return f"{b_sec / (1024 * 1024 * 1024):.1f} GB/s"

        return f"↑ {_format(upload_bytes_sec)}  ↓ {_format(download_bytes_sec)}"

    @staticmethod
    def format_bytes(sent_bytes: int, recv_bytes: int) -> str:
        """
        Format bytes into human readable format like 'Sent: 4.2 MB | Recv: 124.5 MB'.
        """
        def _format(b):
            if b < 1024:
                return f"{b} B"
            elif b < 1024 * 1024:
                return f"{b / 1024:.1f} KB"
            elif b < 1024 * 1024 * 1024:
                return f"{b / (1024 * 1024):.1f} MB"
            else:
                return f"{b / (1024 * 1024 * 1024):.1f} GB"

        return f"Sent: {_format(sent_bytes)} | Recv: {_format(recv_bytes)}"
