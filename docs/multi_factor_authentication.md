# Multi-Factor Authentication

Multi-factor authentication (MFA) requires you to prove your identity in two ways: something you know (password) and something you have (a device or code). This makes it far harder for attackers to access your accounts even if they have your password.

## At a glance

- MFA is required for sensitive accounts (email, admin, VPN).
- Preferred methods: authenticator app or hardware key.
- SMS codes work but are less secure.
- Save backup codes in a safe place.
- Unexpected MFA prompts might be a scam.

## Purpose

The purpose is to stop attackers who have your password from accessing your accounts.

## Scope

This applies to all sensitive accounts: email, system logins, admin access, and VPN.

## Key terms

- **MFA** requires two forms of proof.
- **Authenticator app** generates codes on your phone (most secure).
- **Hardware key** is a physical device you press to prove identity (most secure).
- **SMS** sends a code via text message (less secure but acceptable).
- **Backup codes** let you access an account if you lose your device.

## How MFA works

When you log in, you enter your password. Then the system asks for a second proof: a code from your authenticator app, a tap on a hardware key, or an SMS code sent to your phone. Without that second proof, access is denied, even with the correct password.

MFA process:
1. Enter password
2. System asks for second proof
3. You provide it (app code, key tap, or SMS)
4. Access granted

## Preferred methods

**Authenticator app (most secure)**: Download an app like Google Authenticator or Authy on your phone. It generates a 6-digit code every 30 seconds. Use this if possible.

Pros:
- Works offline
- Can't be intercepted
- Works everywhere
- No dependency on phone number

Cons:
- Need to keep phone with you

**Hardware security key (most secure)**: A physical USB or Bluetooth device you keep with you. Press the button to prove identity. This is the gold standard.

Pros:
- Immune to phishing
- Can't be guessed
- Very secure
- Physical backup

Cons:
- Need to purchase and carry
- One device per account

**SMS (acceptable but less secure)**: Codes are texted to your phone. Works but can be intercepted or redirected.

Pros:
- No app needed
- Uses existing phone

Cons:
- Can be intercepted
- Depends on phone number
- Slower

## Setting up MFA

MFA setup is usually quick: you enable it in account settings, choose a method, and test it. You'll be asked to save backup codes (6-8 digit codes that work if you lose your device).

Setup steps:
1. Go to account security settings
2. Enable MFA
3. Choose a method (app, key, or SMS)
4. Follow prompts to activate
5. Test the method
6. Save backup codes

## Backup codes

When you set up MFA, the system gives you 6-10 backup codes, each usable once. Save these in a safe place (password manager, safe, written down) separate from your phone and device. If you lose your phone or key, you can use a backup code to log in, then re-set up MFA.

Backup codes:
- Use one per login
- Each works once
- Keep safe (not in cloud, not with password)
- Use if you lose your device
- Request new codes after using several

## Recovery if you lose your device

If you lose the phone or key that has your MFA:

1. Try to log in
2. Choose "I don't have my code"
3. Use a backup code
4. Log in
5. Set up MFA again on a new device

If you've used all backup codes, contact the help desk for recovery.

## MFA on a new device

If you get a new phone, set up MFA again before you need it (or keep your old phone long enough to transfer).

Transfer MFA:
1. Keep old phone available
2. Log into account on new phone
3. Disable MFA on old phone (if possible)
4. Set up MFA on new phone
5. Confirm it works
6. Delete app from old phone

## Suspicious MFA prompts

If you get an unexpected MFA prompt (someone trying to log into your account), do not approve it. Attackers sometimes trigger MFA prompts hoping you'll approve them by mistake. If you get unexpected prompts:

1. Don't approve
2. Check if someone is trying to access your account
3. Change your password
4. Report to help desk

## Scenarios

**You set up an authenticator app for your email.**
Every time you log in, the system asks for the current code from the app. You provide it; you're logged in.

**Your phone dies and you need to access your account.**
Use a backup code. Once logged in, set up MFA on a new phone.

**You get an unexpected MFA prompt while asleep.**
Don't approve. Someone is trying to access your account. Change your password immediately.

## Do's and don'ts

Do:

- Use authenticator app or hardware key.
- Save backup codes safely.
- Set up MFA promptly.
- Keep phone charged.

Don't:

- Use SMS only (acceptable but not preferred).
- Lose backup codes.
- Approve unexpected prompts.
- Share codes.

## Common questions

**Is MFA slow?**
No, codes are generated instantly on your phone.

**What if my phone is lost and I don't have backup codes?**
Contact help desk. Recovery is possible but requires identity verification.

**Can authenticator apps be hacked?**
They generate codes offline; far harder to intercept than SMS.

## Putting it into practice

MFA is straightforward once set up.

1. Enable MFA in account settings.
2. Choose authenticator app or hardware key.
3. Scan QR code or connect key.
4. Test it works.
5. Save backup codes somewhere safe (password manager, home safe).
6. Confirm setup complete.

## Extended glossary

- **TOTP** (time-based one-time password) is how authenticator apps work.
- **FIDO2** is the standard for hardware keys.
- **Phishing-resistant** means the method can't be tricked by fake logins (hardware keys).

## Quick reference

| Method | Security | Setup time |
| --- | --- | --- |
| Authenticator app | High | 5 min |
| Hardware key | Very high | 10 min |
| SMS | Medium | 2 min |
| Backup codes | Backup only | - |

## Key reminders

- MFA is required for sensitive accounts.
- Authenticator app or hardware key preferred.
- Save backup codes safely.
- Don't approve unexpected prompts.
- MFA is fast; barely noticeable.

## Related policies

- Password Policy
- Privileged Access Management
- Mobile Device Management
- Account Provisioning

## Summary

MFA requires a password plus a second proof (app code, hardware key, or SMS). Authenticator apps or hardware keys are most secure. Save backup codes safely. Don't approve unexpected MFA prompts—someone might be trying to hack your account.
