from dataclasses import dataclass
from datetime import datetime

@dataclass
class PingResult:
    timestamp: datetime
    host: str
    latency_ms: float | None  # None if packet lost / timed out
    status: bool              # True if online (successful ping), False if offline
    bytes_sent: int
    error_msg: str | None = None
