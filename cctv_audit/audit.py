"""Check the settings in an inventory without contacting cameras."""

from urllib.parse import urlsplit

from .inventory import FLAGS


def audit_camera(camera):
    findings = []

    if urlsplit(camera["url"]).scheme == "http":
        findings.append({
            "severity": "warning",
            "code": "unencrypted-management",
            "message": "Management URL uses HTTP. Enable HTTPS where supported.",
        })

    if camera.get("authentication_enabled") is False:
        findings.append({
            "severity": "high",
            "code": "authentication-disabled",
            "message": "Enable authentication and unique credentials.",
        })

    if camera.get("firmware_current") is False:
        findings.append({
            "severity": "warning",
            "code": "firmware-outdated",
            "message": "Review vendor updates and install supported firmware.",
        })

    if camera.get("remote_access_enabled") is True:
        findings.append({
            "severity": "warning",
            "code": "remote-access-enabled",
            "message": "Review remote access; restrict it to approved users and networks.",
        })

    for flag in FLAGS:
        if camera.get(flag) is None:
            label = flag.replace("_", " ")
            findings.append({
                "severity": "unknown",
                "code": flag + "-unknown",
                "message": f"Verify {label}; no value was supplied.",
            })

    return {
        "name": camera["name"],
        "url": camera["url"],
        "findings": findings,
    }


def audit_inventory(cameras):
    results = []
    summary = {"high": 0, "warning": 0, "unknown": 0}

    for camera in cameras:
        result = audit_camera(camera)
        results.append(result)

        for finding in result["findings"]:
            summary[finding["severity"]] += 1

    return {
        "basis": "Based on your inventory settings; not independently verified.",
        "summary": summary,
        "cameras": results,
    }

