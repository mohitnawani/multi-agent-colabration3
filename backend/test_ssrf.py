import sys
sys.path.insert(0, r'C:\Users\mohit\Desktop\Excellence Technologies\multi-agent-collaboration\backend')

from app.services.tools.research_tools import _validate_url, _is_private_or_loopback_host

# Test private IPs - should be blocked (True = private)
tests = [
    ("10.0.0.1", True),
    ("192.168.1.1", True),
    ("172.16.0.1", True),
    ("169.254.169.254", True),
    ("127.0.0.1", True),
    ("8.8.8.8", False),  # public
    ("localhost", True),  # loopback
    ("example.com", None),  # will check validate result
    ("ftp://example.com", None),  # bad scheme
    ("::1", True),  # IPv6 loopback
    ("fc00::1", True),  # IPv6 ULA
]

print("=== _is_private_or_loopback_host tests ===")
for host, expected in tests:
    if host in ("localhost", "example.com", "ftp://example.com", "::1", "fc00::1"):
        continue
    result = _is_private_or_loopback_host(host)
    status = "PASS" if result == expected else "FAIL"
    print(f"  {host}: got={result}, expected={expected} [{status}]")

print()
print("=== _validate_url tests ===")
v1 = _validate_url("http://169.254.169.254/latest/meta-data/iam/security-credentials/")
print(f"  169.254 metadata: {v1}")

v2 = _validate_url("http://10.0.0.1/")
print(f"  10.0.0.1: {v2}")

v3 = _validate_url("http://192.168.1.1/")
print(f"  192.168.1.1: {v3}")

v4 = _validate_url("http://172.16.0.1/")
print(f"  172.16.0.1: {v3}")

v5 = _validate_url("http://localhost:8080/")
print(f"  localhost: {v5}")

v6 = _validate_url("http://example.com/")
print(f"  example.com: {v6}")

v7 = _validate_url("ftp://example.com/")
print(f"  ftp://: {v7}")

v8 = _validate_url("http://8.8.8.8/")
print(f"  8.8.8.8: {v8}")

v9 = _validate_url("http://fc00::1/")
print(f"  fc00::1: {_validate_url('http://fc00::1/')}")