import re

# Regex for IPv4 addresses
IP_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

# Regex for hostname / domains (covers standard subdomains and domains)
DOMAIN_PATTERN = re.compile(
    r"^(?:[a-zA-Z0-9]"
    r"(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"[a-zA-Z]{2,6}$"
)

# Regex for localhost or simple single-label names
LOCAL_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")

def is_valid_host(host: str) -> bool:
    """
    Validate if the provided host is a valid IPv4 address or domain/hostname.
    """
    if not host:
        return False
        
    host = host.strip()
    
    # Check if IPv4
    if IP_PATTERN.match(host):
        return True
        
    # Check if domain name
    if DOMAIN_PATTERN.match(host):
        return True
        
    # Check if simple local name (e.g. localhost, router)
    if LOCAL_PATTERN.match(host):
        return True
        
    return False
