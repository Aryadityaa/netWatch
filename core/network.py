import logging
import os
import re
import subprocess
import time
import ping3

logger = logging.getLogger("NetWatch")

# Regular expression to extract response time from Windows ping output
# Example: "Reply from 8.8.8.8: bytes=32 time=12ms TTL=55" or "time<1ms"
WIN_PING_TIME_RE = re.compile(r"time[=<]([0-9]+)\s*ms", re.IGNORECASE)

def ping_host(host: str, timeout_ms: int = 2000) -> tuple[float | None, int, str | None]:
    """
    Ping a host and return (latency_ms, bytes_received, error_message).
    latency_ms is None if the host is unreachable or timed out.
    """
    timeout_s = timeout_ms / 1000.0
    bytes_sent = 32  # standard ping size

    try:
        # First attempt: Try standard ping3 raw socket ping
        # ping3.ping returns delay in seconds (float) or None/False
        start_time = time.perf_counter()
        delay = ping3.ping(host, timeout=timeout_s, unit="ms")
        
        if delay is None or delay is False:
            return None, bytes_sent, "Request timed out"
            
        return float(delay), bytes_sent, None

    except PermissionError:
        # Fallback to system ping.exe on Windows when raw socket permission is missing
        logger.debug(f"Permission error using raw sockets for host {host}. Falling back to system ping.exe.")
        return _system_ping_fallback(host, timeout_ms)
        
    except Exception as e:
        logger.debug(f"Ping exception using ping3 for host {host}: {e}. Falling back to system ping.exe.")
        return _system_ping_fallback(host, timeout_ms)

def _system_ping_fallback(host: str, timeout_ms: int) -> tuple[float | None, int, str | None]:
    """
    Subprocess fallback to Windows system ping.exe.
    """
    bytes_sent = 32
    try:
        # -n 1: 1 packet
        # -w timeout_ms: timeout in milliseconds
        # -l 32: load size 32 bytes
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), "-l", str(bytes_sent), host]
        
        # Run process hidden, no console window popup
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE

        process = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=(timeout_ms / 1000.0) + 1.0,
            startupinfo=startupinfo
        )
        
        if process.returncode != 0:
            return None, bytes_sent, f"Ping command exited with code {process.returncode}"
            
        output = process.stdout
        
        # Check for timeout or unreachable
        if "timed out" in output.lower() or "unreachable" in output.lower() or "failure" in output.lower():
            return None, bytes_sent, "Request timed out or host unreachable"
            
        # Parse time
        match = WIN_PING_TIME_RE.search(output)
        if match:
            latency = float(match.group(1))
            # If it reports <1ms, we return a tiny float like 0.5ms
            if "time<1ms" in output.lower() or "time<1 ms" in output.lower():
                latency = 0.5
            return latency, bytes_sent, None
            
        return None, bytes_sent, "Failed to parse ping output"
        
    except subprocess.TimeoutExpired:
        return None, bytes_sent, "Subprocess timeout expired"
    except Exception as e:
        logger.error(f"System ping fallback failed for host {host}: {e}")
        return None, bytes_sent, str(e)
