"""Read-only connection guidance from actual discovery state; no extra USB or privileged probes."""
from __future__ import annotations

import subprocess

from ..platform import drivers
from ..transport.base import TransportError


def discover(detect, adb, fastboot):
    """Keep a typed, redacted failure rather than sending subprocess argv/tracebacks to QML."""
    try:
        return {"devices": detect(adb, fastboot)}
    except TransportError as error:
        return {"code": error.category, "message": str(error)}
    except subprocess.TimeoutExpired:
        return {"code": "timeout", "message": "Device discovery timed out."}
    except FileNotFoundError:
        return {"code": "tool-missing", "message": "A platform-tools executable could not be found."}
    except PermissionError:
        return {"code": "permission", "message": "An executable or USB probe was denied access."}
    except OSError:
        return {"code": "tool-error", "message": "A platform-tools executable could not be started."}
    except Exception:
        return {"code": "probe-failed", "message": "Device discovery failed. Check the connection and platform-tools."}


def driver_hint():
    """Presence of a driver package/rules file is only a host-side hint."""
    try:
        status = drivers.status()
    except OSError:
        return "unknown"
    if status.platform == "Windows":
        key = "windows-package" if status.installed else "windows-missing"
    elif status.platform == "Linux":
        key = "linux-rules" if status.installed else "linux-missing"
    else:
        key = "macos"
    return key
