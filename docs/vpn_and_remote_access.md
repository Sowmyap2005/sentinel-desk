# VPN and Remote Access

The virtual private network, or VPN, creates an encrypted tunnel between your device and the company network so you can work safely from outside the office. This policy covers when and how to use it.

## At a glance

- Use VPN whenever accessing internal systems from outside the office.
- Only company-managed or compliant personal devices may connect.
- Keep the VPN client updated.
- Disconnect when you're done working.
- Never share VPN credentials.

## Purpose

The purpose is to protect your connection when working from untrusted networks.

## Scope

This applies to all remote access to company systems.

## When to connect

You must connect to the VPN whenever you access internal systems from outside the office, such as from home, a hotel, an airport, or a café. On these networks other people may be able to watch unprotected traffic, and the VPN keeps your connection private. You do not need the VPN for ordinary public websites that are unrelated to work.

Must use VPN:
- Home internet
- Hotel Wi-Fi
- Airport networks
- Public café Wi-Fi
- Any non-office network

Don't need VPN:
- Office corporate Wi-Fi
- Public websites (news, weather)
- Non-work apps

## Which devices may connect

Only company-managed devices, or personal devices that meet the device compliance rules, may connect to the VPN. This stops an insecure or infected machine from reaching internal systems. Connecting through the VPN does not expand what you are allowed to use; your normal access limits still apply, so you cannot reach systems your role does not permit.

## Using it responsibly

Keep the VPN client updated when prompted, and connect before you open internal tools rather than after. Disconnect when you finish work for the day so the tunnel is not left open unattended. Never share your VPN profile, certificate, or credentials with anyone, as that would let an unknown device into the network under your name.

Good VPN habits:
- Connect before opening internal apps
- Update the client when prompted
- Disconnect at end of day
- Never share credentials
- Never connect shared devices

## Public and home networks

On public Wi-Fi, treat everything as untrusted and rely on the VPN. At home, secure your own router with a strong password and current firmware, since it is the first hop for your work traffic.

Home security:
- Strong router password
- Current firmware (auto-update if possible)
- WPA3 or WPA2 encryption
- Hide SSID if paranoid
- Guest network for visitors

## If something seems wrong

If the VPN behaves strangely, drops repeatedly, or asks you to install or accept something unexpected, stop and contact the help desk. Attackers sometimes imitate VPN prompts to trick people into installing malware, so it is worth checking rather than clicking through.

Red flags:
- VPN suddenly asks for password update
- Unexpected installation prompts
- Connection drops for no reason
- Certificate warnings
- Requests from unknown senders

## Scenarios

**You're at a café and need to check company email.**
Connect to VPN first, then open email.

**Your home Wi-Fi password is weak.**
Change it to something strong and random.

**A prompt appears asking to update your VPN.**
Don't trust pop-ups. Contact IT to confirm.

## Do's and don'ts

Do:

- Use VPN on untrusted networks.
- Update the client.
- Disconnect at end of day.

Don't:

- Share VPN credentials.
- Use on unmanaged devices.
- Ignore software prompts.
- Leave VPN connected unattended.

## Extended glossary

- **Tunnel** is an encrypted connection.
- **Client** is the VPN software.
- **Certificate** proves your device is trusted.

## Quick reference

| Situation | Action |
| --- | --- |
| At office | No VPN needed |
| At home | Use VPN for work |
| Public Wi-Fi | Use VPN always |
| Done for the day | Disconnect |
| Update prompt appears | Verify with IT first |

## Key reminders

- Public networks = VPN required.
- Update the client.
- Disconnect at end of day.
- Never share credentials.
- Verify unexpected prompts.

## Related policies

- Device Compliance
- Multi-Factor Authentication
- Wi-Fi and Network Usage

## VPN connection process

Connecting to VPN:
1. Open VPN client app
2. Enter username and password (or certificate if required)
3. Enter MFA code if prompted
4. Click connect
5. Wait for connection established
6. Now traffic is encrypted

The process is straightforward; most devices can remember credentials for auto-login.

## VPN troubleshooting

**Connection refused**: VPN server may be down. Try again in a few minutes or contact help desk.

**Authentication failed**: Wrong password or username. Verify credentials or reset password.

**Connection drops frequently**: Unstable internet (try again later) or VPN settings issue. Contact help desk.

**Slow performance**: VPN adds overhead. Some slowness is normal. Excessive slowness may indicate server load. Contact help desk if unbearable.

## Split tunneling

Some VPN clients support split tunneling: work traffic goes through VPN, personal traffic goes direct. This is usually OK but less secure. Check company policy; some companies don't allow it.

## Mobile VPN

On a mobile phone (iOS or Android), the VPN is configured through the company's mobile app or MDM. Once enrolled, VPN is automatic when you access company systems.

## VPN profile security

Your VPN profile (credentials, keys) is sensitive. Don't:
- Share it with others
- Email it
- Store it in personal cloud storage
- Write it down

The password manager or secure storage on your device is fine.

## Always-on VPN

Some devices can be set to always connect VPN (always-on VPN). This means if VPN disconnects, internet access is blocked until VPN reconnects. This is secure but can be annoying. Some companies require it.

## VPN and public hotspot

The combination is the safest: VPN encrypts all traffic on public Wi-Fi. If you use public Wi-Fi without VPN, your credentials and data can be intercepted.

## Home network security (critical)

If you work from home frequently:
- Use a strong router password (20+ characters, not "admin123")
- Update router firmware (usually auto-update available)
- Use WPA3 or WPA2 encryption (not open or WEP)
- Hide SSID if paranoid (minor benefit, mostly security through obscurity)
- Disable WPS (Wi-Fi Protected Setup; it's insecure)

Your home network is the entry point for VPN traffic from home. Secure it.

## Guest network at home

If guests visit, give them the guest Wi-Fi network, not the main one. Guest networks are isolated.

## VPN and your provider

Your ISP can see you're using VPN (but not what's in it). This is fine; VPN usage is normal. Some countries restrict VPN; know your local laws.

## VPN expiration

Your VPN client, credentials, and certificates may expire. You'll usually get a warning. Renew them before they expire or you'll lose remote access.

## Summary

Use VPN whenever accessing internal systems from outside the office. Keep the client updated, disconnect at end of day, and never share credentials. On public Wi-Fi, VPN is essential.
