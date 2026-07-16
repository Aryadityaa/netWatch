import logging
import threading
import time
from datetime import datetime
from collections import deque
from models.ping_result import PingResult
from models.outage import Outage
from core.network import ping_host
from utils.constants import (
    DEFAULT_PING_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_GRAPH_SAMPLE_SIZE,
    ALERT_PACKET_LOSS_THRESHOLD,
    ALERT_LATENCY_THRESHOLD
)

logger = logging.getLogger("NetWatch")

class HostMonitor:
    def __init__(
        self,
        host: str,
        interval: float = DEFAULT_PING_INTERVAL,
        timeout_ms: int = DEFAULT_TIMEOUT,
        sample_size: int = DEFAULT_GRAPH_SAMPLE_SIZE,
        on_ping_callback=None,
        on_status_change_callback=None,
        on_alert_callback=None
    ):
        self.host = host
        self.interval = interval
        self.timeout_ms = timeout_ms
        self.sample_size = sample_size
        
        # Callbacks
        self.on_ping_callback = on_ping_callback
        self.on_status_change_callback = on_status_change_callback
        self.on_alert_callback = on_alert_callback

        # Threading controls
        self.lock = threading.Lock()
        self._stop_event = threading.Event()
        self._running_event = threading.Event()
        self._thread = None

        # Statistics & State
        self.is_monitoring = False
        self.is_paused = False
        self.current_state = "Offline"  # Default start state till first ping
        
        # Historical lists (thread-safe via self.lock)
        self.ping_history = deque(maxlen=1000)
        self.outage_history = []
        self.current_outage = None
        
        # Running metrics
        self.total_sent = 0
        self.total_received = 0
        self.min_latency = float("inf")
        self.max_latency = 0.0
        self.avg_latency = 0.0
        self.last_latency = None
        
        # Duration tracking
        self.start_time = None
        self.accumulated_duration = 0.0
        self.last_active_start_time = None

        # Alert thresholds tracking
        self.last_packet_loss_alert_time = 0.0
        self.last_latency_alert_time = 0.0

    def start(self) -> None:
        """
        Start the background monitoring thread.
        """
        with self.lock:
            if self.is_monitoring:
                return
            
            self._stop_event.clear()
            self._running_event.set()
            self.is_monitoring = True
            self.is_paused = False
            
            now = datetime.now()
            if self.start_time is None:
                self.start_time = now
            self.last_active_start_time = now
            
            self._thread = threading.Thread(
                target=self._run_loop,
                name=f"MonitorThread-{self.host}",
                daemon=True
            )
            self._thread.start()
            logger.info(f"Monitoring started for host: {self.host}")

    def pause(self) -> None:
        """
        Pause monitoring.
        """
        with self.lock:
            if not self.is_monitoring or self.is_paused:
                return
            
            self._running_event.clear()
            self.is_paused = True
            
            # Save duration active so far
            if self.last_active_start_time:
                self.accumulated_duration += (datetime.now() - self.last_active_start_time).total_seconds()
                self.last_active_start_time = None
                
            logger.info(f"Monitoring paused for host: {self.host}")

    def resume(self) -> None:
        """
        Resume monitoring.
        """
        with self.lock:
            if not self.is_monitoring or not self.is_paused:
                return
            
            self.is_paused = False
            self.last_active_start_time = datetime.now()
            self._running_event.set()
            logger.info(f"Monitoring resumed for host: {self.host}")

    def stop(self) -> None:
        """
        Stop monitoring and join the thread.
        """
        self._stop_event.set()
        self._running_event.set()  # Unblock wait if paused
        
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
            
        with self.lock:
            self.is_monitoring = False
            self.is_paused = False
            
            # Save final active duration
            if self.last_active_start_time:
                self.accumulated_duration += (datetime.now() - self.last_active_start_time).total_seconds()
                self.last_active_start_time = None
                
            # If stopped during outage, close it
            if self.current_outage:
                now = datetime.now()
                self.current_outage.end_time = now
                self.current_outage.duration_seconds = (now - self.current_outage.start_time).total_seconds()
                self.outage_history.append(self.current_outage)
                self.current_outage = None
                
            logger.info(f"Monitoring stopped for host: {self.host}")

    def get_duration(self) -> float:
        """
        Get total duration monitored in seconds (excluding paused periods).
        """
        with self.lock:
            duration = self.accumulated_duration
            if self.is_monitoring and not self.is_paused and self.last_active_start_time:
                duration += (datetime.now() - self.last_active_start_time).total_seconds()
            return duration

    def get_stats(self) -> dict:
        """
        Thread-safe method to return a snapshot of the current stats.
        """
        with self.lock:
            history_list = list(self.ping_history)
            
            # Compute rolling packet loss (last 'sample_size' items)
            recent_samples = history_list[-self.sample_size:] if history_list else []
            recent_sent = len(recent_samples)
            recent_lost = sum(1 for r in recent_samples if not r.status)
            rolling_loss = (recent_lost / recent_sent * 100.0) if recent_sent > 0 else 0.0

            # Compute overall packet loss
            loss_pct = ((self.total_sent - self.total_received) / self.total_sent * 100.0) if self.total_sent > 0 else 0.0

            return {
                "host": self.host,
                "state": "Paused" if self.is_paused else ("Online" if self.current_state == "Online" and self.is_monitoring else ("Offline" if self.is_monitoring else "Stopped")),
                "total_sent": self.total_sent,
                "total_received": self.total_received,
                "total_failed": self.total_sent - self.total_received,
                "packet_loss_pct": loss_pct,
                "rolling_packet_loss_pct": rolling_loss,
                "min_latency": self.min_latency if self.min_latency != float("inf") else 0.0,
                "max_latency": self.max_latency,
                "avg_latency": self.avg_latency,
                "last_latency": self.last_latency,
                "duration": self.get_duration(),
                "outages_count": len(self.outage_history) + (1 if self.current_outage else 0)
            }

    def _run_loop(self) -> None:
        """
        Core monitoring loop running in background thread.
        """
        while not self._stop_event.is_set():
            # Wait if paused
            self._running_event.wait()
            if self._stop_event.is_set():
                break

            now = datetime.now()
            
            # Execute ping
            latency, bytes_sent, err = ping_host(self.host, self.timeout_ms)
            
            # Create ping result
            result = PingResult(
                timestamp=now,
                host=self.host,
                latency_ms=latency,
                status=(latency is not None),
                bytes_sent=bytes_sent,
                error_msg=err
            )
            
            # Update metrics under lock
            with self.lock:
                self.ping_history.append(result)
                self.total_sent += 1
                self.last_latency = latency
                
                if result.status:
                    self.total_received += 1
                    self.min_latency = min(self.min_latency, latency)
                    self.max_latency = max(self.max_latency, latency)
                    # Running average calculation
                    self.avg_latency = ((self.avg_latency * (self.total_received - 1)) + latency) / self.total_received
                
                # Check for state transitions (Online/Offline)
                self._handle_state_transition(result.status, now)
                
                # Calculate current status snapshot to evaluate alert conditions
                stats = self.get_stats()

            # Execute alerts outside lock to prevent deadlock inside callbacks
            self._evaluate_alerts(result, stats)
            
            # Fire general ping update callback
            if self.on_ping_callback:
                try:
                    self.on_ping_callback(result, stats)
                except Exception as e:
                    logger.debug(f"Error in on_ping_callback: {e}")

            # Sleep using event wait (allows instant wakeup when stopping)
            self._stop_event.wait(self.interval)

    def _handle_state_transition(self, is_online: bool, now: datetime) -> None:
        """
        Update the outage states and fire state change callbacks under lock.
        """
        previous_state = self.current_state
        
        if is_online:
            self.current_state = "Online"
            if self.current_outage:
                # Host recovered
                outage = self.current_outage
                outage.end_time = now
                outage.duration_seconds = (now - outage.start_time).total_seconds()
                self.outage_history.append(outage)
                self.current_outage = None
                
                logger.info(f"Host {self.host} recovered. Outage lasted {outage.duration_seconds:.1f}s")
                
                # Notify callback
                if self.on_status_change_callback:
                    # Start thread to not block monitor
                    threading.Thread(
                        target=self.on_status_change_callback,
                        args=(self.host, "Online", outage),
                        daemon=True
                    ).start()
        else:
            self.current_state = "Offline"
            if not self.current_outage:
                # Host went offline
                self.current_outage = Outage(host=self.host, start_time=now)
                logger.warning(f"Host {self.host} went offline!")
                
                if self.on_status_change_callback:
                    threading.Thread(
                        target=self.on_status_change_callback,
                        args=(self.host, "Offline", self.current_outage),
                        daemon=True
                    ).start()

    def _evaluate_alerts(self, result: PingResult, stats: dict) -> None:
        """
        Check if thresholds are exceeded and trigger alerts.
        """
        if not self.on_alert_callback:
            return
            
        now_ts = time.time()
        
        # 1. Packet Loss Exceeds 20%
        # Rate limit alert to once every 10 seconds to avoid flooding
        if stats["rolling_packet_loss_pct"] >= ALERT_PACKET_LOSS_THRESHOLD:
            if now_ts - self.last_packet_loss_alert_time > 10.0:
                self.last_packet_loss_alert_time = now_ts
                threading.Thread(
                    target=self.on_alert_callback,
                    args=(self.host, "packet_loss", f"Packet loss reached {stats['rolling_packet_loss_pct']:.1f}%"),
                    daemon=True
                ).start()

        # 2. Latency Exceeds 200 ms (only if status is online)
        if result.status and result.latency_ms >= ALERT_LATENCY_THRESHOLD:
            if now_ts - self.last_latency_alert_time > 10.0:
                self.last_latency_alert_time = now_ts
                threading.Thread(
                    target=self.on_alert_callback,
                    args=(self.host, "high_latency", f"Latency exceeded threshold: {result.latency_ms:.1f} ms"),
                    daemon=True
                ).start()
