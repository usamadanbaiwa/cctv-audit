# CCTV Audit

Keep a list of your cameras, check the file for mistakes, and review settings
that may need attention. You can also check whether each camera's web page
responds.

[![Tests](https://github.com/usamadanbaiwa/cctv-audit/actions/workflows/tests.yml/badge.svg)](https://github.com/usamadanbaiwa/cctv-audit/actions/workflows/tests.yml)

Requires **Python 3.10 or newer**. No extra Python packages are needed to run it.
Use it with cameras you own or have permission to check.

## Try it

```sh
git clone https://github.com/usamadanbaiwa/cctv-audit.git
cd cctv-audit
python main.py inventory examples/cameras.json
python main.py audit examples/cameras.json --fail-on never
```

Use `python3` if that's the Python command on your system. Both commands run
offline: they read the inventory file without contacting cameras.

| Command | What it does | Contacts cameras? |
| --- | --- | --- |
| `validate` | Check the file format, addresses, and duplicate entries | No |
| `inventory` | Show the cameras in the file | No |
| `audit` | Flag settings that need review | No |
| `check` | Send an HTTP HEAD request to each listed web address | Yes |

Run `python main.py --help` for the command list, or add `--help` after a
command to see its options.

## Installation

Running `main.py` directly doesn't need an install. To get the `cctv-audit`
command, install from the checkout in a virtual environment. You can also
run commands with `python -m cctv_audit`; it accepts the same options.

Create a virtual environment:

```sh
python -m venv .venv
```

Activate it on Linux or macOS:

```sh
source .venv/bin/activate
```

Or in Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Then install from the checkout:

```sh
python -m pip install -e .
cctv-audit --help
```

If PowerShell blocks activation, run
`.venv\Scripts\python.exe -m pip install -e .` and
`.venv\Scripts\cctv-audit.exe --help` directly.

On Termux, install Python and Git with `pkg update` and
`pkg install python git`, then clone.

To update a checkout, first review or commit your changes, then run
`git pull --ff-only`. If you installed the command, run
`python -m pip install -e .` again to refresh its metadata.

## Add your cameras

Copy `examples/cameras.json` to `cameras.local.json` and replace the examples
with your camera details. Git ignores `cameras.local.json`.

```json
{
  "cameras": [
    {
      "name": "Front entrance",
      "url": "https://192.0.2.10/",
      "location": "Main building",
      "authentication_enabled": true,
      "firmware_current": null,
      "remote_access_enabled": false
    }
  ]
}
```

Replace the example URL with your camera's web management address. Don't put
passwords or tokens in the file.

Only `name` and `url` are required. `location` is an optional label. The three
settings accept `true`, `false`, or `null`:

- `authentication_enabled`: does the camera require a login?
- `firmware_current`: have you checked that its firmware is up to date?
- `remote_access_enabled`: is remote access enabled?

Use `null` or leave a setting out when you don't know the answer.

### File format and limits

The file must be a UTF-8 JSON object with one field, `cameras`, containing
between 1 and 100 camera entries.

| Field | Accepted value |
| --- | --- |
| `name` | Required string, 1–200 characters |
| `url` | Required HTTP or HTTPS URL, up to 2048 characters |
| `location` | Optional string, 1–200 characters |
| `authentication_enabled` | `true`, `false`, or `null` |
| `firmware_current` | `true`, `false`, or `null` |
| `remote_access_enabled` | `true`, `false`, or `null` |

Names are compared without regard to case. Duplicate names and normalized URLs
are rejected, as are unknown fields and numbers used in place of booleans.

URLs support IPv4, IPv6, DNS names, custom ports, and paths. International
hostnames and paths are encoded for HTTP. Credentials, query strings,
fragments, whitespace, control characters, and backslashes aren't accepted.
Multicast and unspecified IPs aren't accepted either.

## Review the settings

```sh
python main.py validate cameras.local.json
python main.py audit cameras.local.json
```

The audit reads what you wrote in the file. **It doesn't log in to the cameras
or discover their settings.**

It reports **high** when authentication is marked disabled, **warning** for
HTTP, outdated firmware, or enabled remote access, and **unknown** for missing
settings. A report with no findings isn't proof that a camera is secure.

The audit returns exit code 1 when it finds a high issue. Use `--fail-on warning`
to include warnings, or `--fail-on never` to display the report without failing.

## Check a connection

```sh
python main.py check cameras.local.json --authorized --timeout 5
```

`--authorized` confirms you have permission to contact every camera in the
file. This sends a HEAD request to each address, one at a time. It checks the
response status without reading the page or video.

Some cameras don't support HEAD and return 405; that doesn't necessarily
mean they're offline.

### Connection results

| Status | Meaning |
| --- | --- |
| `responding` | HTTP 2xx |
| `access-restricted` | HTTP 401 or 403 |
| `redirect-not-followed` | HTTP 3xx; the redirect destination wasn't requested |
| `http-error` | Another HTTP status, including 405 when HEAD isn't supported |
| `unreachable` | A DNS, TLS, connection, or timeout error |

A response only tells you what happened at that URL. It doesn't identify the
device or prove that its other pages require authentication.

Checks run sequentially without retries. The entire file is validated before
the first request. TLS certificate verification stays enabled. Requests bypass
environment proxies, and response bodies aren't read.

`--timeout` accepts a finite number greater than zero and defaults to five
seconds. It applies to HTTP operations; system DNS resolution can take longer.

## Save a report

```sh
python main.py audit cameras.local.json --json --fail-on never
python main.py inventory cameras.local.json --output report.json
```

Reports can contain camera addresses and locations, so check them before
sharing.

### Output and color options

All four commands accept:

| Option | Effect |
| --- | --- |
| `--json` | Print JSON to stdout |
| `-o FILE`, `--output FILE` | Save JSON to a new UTF-8 file |
| `--color auto` | Use color in supported interactive terminals; the default |
| `--color always` | Force color, even when `NO_COLOR` is set |
| `--color never` | Disable color |

The parent directory for an output file must already exist. Existing files
aren't overwritten. Save notices and errors go to stderr.

Automatic color respects `NO_COLOR`, `TERM=dumb`, and redirected output.
You can put `--color` before or after the command. JSON and saved reports never
contain color codes.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Command completed successfully |
| 1 | A file/request error, an unsuccessful connection result, or an audit threshold was reached |
| 2 | Invalid arguments, including `check` without `--authorized` |
| 130 | Interrupted with Ctrl+C |

For connection checks, both `responding` and `access-restricted` count as
successful responses. Other results return code 1.

For audits, `--fail-on high` is the default. `--fail-on warning` also fails on
warnings. `--fail-on never` ignores findings when choosing the exit code, but
file errors still return 1. Unknown settings alone don't fail an audit.

## Development

Run the tests from the project folder:

```sh
python -m unittest discover -s tests -v
```

Tests use mock responses

The code is split into inventory validation (`inventory.py`), setting checks
(`audit.py`), HTTP requests (`client.py`), output (`terminal.py`), and command
handling (`cli.py`). These files are in `cctv_audit/`.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

Maintained by [Usama Danbaiwa](https://github.com/usamadanbaiwa).
