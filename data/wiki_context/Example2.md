---
title: Example:Remote VPN Setup
page_id: 9002
source: http://example.local/index.php/Example:Remote_VPN_Setup
revision_id: 87
revision_timestamp: 2025-06-02T14:22:33Z
---

# Example:Remote VPN Setup

Employees working outside the office must connect through the corporate VPN
before accessing internal tools such as GitLab, Jira, or the wiki.

## Supported clients

- **Windows:** GlobalProtect 6.x or WireGuard (pilot group only)
- **macOS:** GlobalProtect or native WireGuard app
- **Linux:** WireGuard with provided `.conf` file

## Installation (Windows) {#installation_windows}

1. Download the installer from the self-service portal.
2. Run `GlobalProtectSetup.exe` as administrator.
3. Enter portal address: `vpn.example.org`
4. Authenticate with your company email and MFA token.

## Split tunneling

By default, only traffic to `10.0.0.0/8` and `172.16.0.0/12` routes
through the VPN. Streaming services and public websites use your local
connection.

To request full-tunnel access (required for some security audits), open
an IT ticket with justification and manager approval.

## Common errors {#common_errors}

### Error 1001: Gateway unreachable

- Verify internet connectivity.
- Disable conflicting VPN software temporarily.
- Try alternate gateway `vpn-backup.example.org`.

### Certificate expired

Re-enroll your device in the portal under **Devices → Re-register**.
Certificates rotate every 90 days.

## Security reminders

- Never share VPN credentials or `.conf` files.
- Lock your screen when stepping away, even on VPN.
- Report lost laptops to security within one hour.

## Related pages

- Example:Password Policy
- Example:Two-Factor Authentication
