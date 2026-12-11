"""Parse commands, run them, and print or save the results."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .audit import audit_inventory
from .client import check_camera, positive_timeout
from .inventory import load_inventory
from .terminal import color_enabled, paint, render, safe


def timeout_arg(value):
    try:
        return positive_timeout(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def parser():
    root = argparse.ArgumentParser(
        prog="cctv-audit",
        description="List cameras, review their settings, and check connections.",
        epilog="Use only with cameras you own or have permission to check.",
    )
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    root.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    commands = root.add_subparsers(dest="command")

    descriptions = {
        "validate": "Check an inventory file for mistakes",
        "inventory": "Display the cameras in a file",
        "audit": "Review the settings in a file",
        "check": "Check whether the listed camera pages respond",
    }
    for name, description in descriptions.items():
        command = commands.add_parser(name, help=description, description=description)
        command.add_argument("file", type=Path, help="Inventory JSON file")
        command.add_argument("--json", action="store_true", help="Print JSON")
        command.add_argument(
            "-o", "--output", type=Path, help="Save JSON to a new file"
        )
        command.add_argument(
            "--color",
            choices=("auto", "always", "never"),
            default=argparse.SUPPRESS,
        )

        if name == "audit":
            command.add_argument(
                "--fail-on",
                choices=("high", "warning", "never"),
                default="high",
                help="Exit 1 for findings at this level or above (default: high)",
            )

        if name == "check":
            command.add_argument(
                "--authorized",
                action="store_true",
                help="Confirm permission to contact every listed camera",
            )
            command.add_argument(
                "--timeout",
                type=timeout_arg,
                default=5,
                help="HTTP timeout in seconds (default: 5)",
            )

    return root


def _audit_failed(summary, fail_on):
    if fail_on == "never":
        return False
    if summary["high"] > 0:
        return True
    return fail_on == "warning" and summary["warning"] > 0


def _run_command(args, cameras):
    """Return the report and whether the command should exit with a failure."""
    if args.command == "validate":
        return {"valid": True, "count": len(cameras)}, False

    if args.command == "inventory":
        return {"count": len(cameras), "cameras": cameras}, False

    if args.command == "audit":
        result = audit_inventory(cameras)
        failed = _audit_failed(result["summary"], args.fail_on)
        return result, failed

    results = []
    for camera in cameras:
        results.append(check_camera(camera, timeout=args.timeout))

    failed = any(
        camera["status"] not in ("responding", "access-restricted")
        for camera in results
    )
    return {"count": len(results), "cameras": results}, failed


def main(argv=None):
    root = parser()
    args = root.parse_args(argv)

    if args.command is None:
        root.print_help()
        return 0

    if args.command == "check" and not args.authorized:
        root.error("check requires --authorized to confirm permission for every listed camera.")

    color = False
    if not args.json:
        color = color_enabled(args.color, sys.stdout)
    error_color = color_enabled(args.color, sys.stderr)

    try:
        # Reject a bad inventory before contacting even the first camera.
        cameras = load_inventory(args.file)
        result, failed = _run_command(args, cameras)
        serialized = json.dumps(result, indent=2, ensure_ascii=True) + "\n"

        if args.output:
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(serialized)
            message = paint(f"Saved JSON to {args.output}", "good", error_color)
            print(message, file=sys.stderr)

        if args.json:
            print(serialized.rstrip())
        else:
            print(render(result, color))
        return int(failed)

    except (ValueError, OSError) as exc:
        label = paint("Error:", "high", error_color)
        print(f"{label} {safe(exc)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())

