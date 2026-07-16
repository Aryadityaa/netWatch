from dataclasses import dataclass
from datetime import datetime

@dataclass
class Outage:
    host: str
    start_time: datetime
    end_time: datetime | None = None
    duration_seconds: float | None = None
