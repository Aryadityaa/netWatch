import json
import logging
import os
import threading
import winsound
from datetime import datetime, timedelta
from plyer import notification
from utils.constants import (
    SETTINGS_FILE,
    DEFAULT_PING_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_GRAPH_SAMPLE_SIZE,
    DEFAULT_THEME,
    DEFAULT_AUTO_SAVE_LOGS,
    DEFAULT_NOTIFICATION_SOUNDS
)

logger = logging.getLogger("NetWatch")

class SettingsManager:
    DEFAULTS = {
        "ping_interval": DEFAULT_PING_INTERVAL,
        "timeout_ms": DEFAULT_TIMEOUT,
        "graph_sample_size": DEFAULT_GRAPH_SAMPLE_SIZE,
        "theme": DEFAULT_THEME,
        "auto_save_logs": DEFAULT_AUTO_SAVE_LOGS,
        "notification_sounds": DEFAULT_NOTIFICATION_SOUNDS
    }

    @classmethod
    def load(cls) -> dict:
        if not os.path.exists(SETTINGS_FILE):
            return cls.DEFAULTS.copy()
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
                merged = cls.DEFAULTS.copy()
                merged.update(data)
                return merged
        except Exception as e:
            logger.error(f"Failed to load settings from {SETTINGS_FILE}: {e}")
            return cls.DEFAULTS.copy()

    @classmethod
    def save(cls, settings: dict) -> None:
        try:
            with open(SETTINGS_FILE, "w") as f:
                json.dump(settings, f, indent=4)
            logger.info("Settings saved successfully.")
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")

def play_sound(sound_type: str) -> None:
    """
    Play a thread-safe system sound using winsound.
    """
    def _play():
        try:
            if sound_type == "offline":
                # Low tone alert
                winsound.Beep(440, 500)
                winsound.Beep(330, 500)
            elif sound_type == "online":
                # Upward tone alert
                winsound.Beep(523, 200)
                winsound.Beep(659, 200)
                winsound.Beep(784, 300)
            elif sound_type == "warning":
                # Short warning beep
                winsound.Beep(880, 250)
            else:
                # Default generic notification sound
                winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception as e:
            logger.debug(f"Failed to play notification sound: {e}")

    # Run in thread to not block the main UI or ping cycle
    threading.Thread(target=_play, daemon=True).start()

def show_desktop_notification(title: str, message: str) -> None:
    """
    Display a Windows desktop toast notification using plyer.
    """
    def _notify():
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="NetWatch",
                timeout=5
            )
        except Exception as e:
            logger.error(f"Failed to display desktop notification: {e}")

    threading.Thread(target=_notify, daemon=True).start()

def format_duration(seconds: float) -> str:
    """
    Format duration into a human-readable string like '2h 15m 12s' or '34s'.
    """
    if seconds is None:
        return "N/A"
    
    td = timedelta(seconds=seconds)
    days = td.days
    hours, remainder = divmod(td.seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if secs > 0 or not parts:
        parts.append(f"{secs}s")
        
    return " ".join(parts)
