"""Format reports and enable colors when the terminal supports them."""

import os

COLORS = {
    "heading": "1;36",
    "good": "32",
    "warning": "33",
    "high": "1;31",
    "unknown": "90",
}


def safe(value):
    """Remove control characters from text supplied by files or servers."""
    return "".join(char if char.isprintable() else " " for char in str(value))


def paint(value, role, enabled):
    text = safe(value)
    if enabled:
        return f"\033[{COLORS[role]}m{text}\033[0m"
    return text


def _enable_windows_colors(stream):
    # Native Windows consoles may need ANSI processing switched on first.
    try:
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetConsoleMode.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]

        handle = msvcrt.get_osfhandle(stream.fileno())
        current = wintypes.DWORD()
        if not kernel.GetConsoleMode(handle, ctypes.byref(current)):
            return False

        enable_ansi = 0x0004
        return bool(kernel.SetConsoleMode(handle, current.value | enable_ansi))
    except (AttributeError, ValueError, OSError):
        return False


def color_enabled(mode, stream):
    if mode == "never":
        return False

    if mode == "auto":
        if "NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb":
            return False
        if not stream.isatty():
            return False

    if os.name == "nt" and stream.isatty():
        enabled = _enable_windows_colors(stream)
        return enabled or mode == "always"

    return True


def _finding_lines(findings, color):
    if not findings:
        return [
            paint(
                "  No findings from your inventory settings; not proof of security.",
                "good",
                color,
            )
        ]

    lines = []
    for finding in findings:
        severity = finding["severity"]
        label = paint(severity.upper(), severity, color)
        lines.append(f"  {label}  {safe(finding['message'])}")
    return lines


def _connection_lines(camera, color):
    status = camera["status"]
    if status in ("responding", "access-restricted"):
        role = "good"
    else:
        role = "warning"

    lines = ["  Status    " + paint(status, role, color)]
    if "http_status" in camera:
        lines.append(f"  HTTP      {camera['http_status']}")
    if "error" in camera:
        lines.append("  Error     " + paint(camera["error"], "high", color))
    return lines


def render(data, color=False):
    lines = [
        paint("CCTV AUDIT  |  Camera inventory toolkit", "heading", color),
        "-" * 48,
    ]

    if "basis" in data:
        summary = data["summary"]
        lines.extend(["", safe(data["basis"])])
        lines.append(
            f"Findings: {summary['high']} high, "
            f"{summary['warning']} warning, {summary['unknown']} unknown"
        )

    if "valid" in data:
        message = f"Valid inventory: {data['count']} camera(s)"
        lines.extend(["", paint(message, "good", color)])

    for index, camera in enumerate(data.get("cameras", []), 1):
        heading = paint(f"[{index}] {camera['name']}", "heading", color)
        lines.extend(["", heading, "  URL       " + safe(camera["url"])])

        if "location" in camera:
            lines.append("  Location  " + safe(camera["location"]))
        if "findings" in camera:
            lines.extend(_finding_lines(camera["findings"], color))
        if "status" in camera:
            lines.extend(_connection_lines(camera, color))

    return "\n".join(lines)

