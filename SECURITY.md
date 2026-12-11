# Security

## Report a problem

Open an issue asking for a private contact channel.
Leave vulnerability details out of that public issue. In the private report,
include the affected version, impact, reproduction steps using made-up data,
and a suggested fix if you have one.

## Camera data

Inventories and reports contain addresses and may include physical locations.
Keep production files out of Git, and review reports before sharing them.
Don't put passwords or tokens in camera URLs.

The offline audit checks settings supplied in the file. It doesn't verify
those settings on the device, and a clean report isn't proof of security.

The connection check sends HEAD requests to the listed URLs after you supply
`--authorized`. It uses the system DNS resolver, connects without environment
proxies, verifies TLS certificates, and stops at redirects. It doesn't read
page or video content.

Review an inventory before running a connection check: its URLs determine
which addresses the tool contacts. Use it only with cameras you own or have
permission to check.

