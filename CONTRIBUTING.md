# Contributing

Bug fixes, clearer docs, and useful camera inventory features are welcome.
For a larger change, open an issue first so we can agree on what it should do.

## Getting started

Fork [cctv-audit](https://github.com/usamadanbaiwa/cctv-audit), create a branch,
and use Python 3.10 or newer. A virtual environment is recommended.

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Working on the code

Keep changes small enough to review. Use descriptive names and straightforward
Python; a short loop is often easier to read than a nested comprehension.
Comments should explain a decision or a surprising bit of behavior.

A few things to preserve:

- `validate`, `inventory`, and `audit` work without network access.
- `check` contacts only listed cameras, after the authorization flag is given.
- TLS checks stay on, redirects stay blocked, and HTTP requests have a timeout.
- JSON output contains no terminal formatting.

Mock HTTP responses in tests and use made-up camera details. Don't commit
credentials, real camera locations, or production inventories.

## Sending a pull request

Explain the problem, what changes for users, and which checks you ran. Update
the docs and changelog when behavior changes. Run the test suite before opening
the PR.

For security issues, follow [SECURITY.md](SECURITY.md) instead of posting details
in a public issue.

