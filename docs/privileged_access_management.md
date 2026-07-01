# Privileged Access Management

Privileged accounts are powerful accounts, such as administrator logins, that can change systems and reach large amounts of data. Because they are prime targets for attackers, this policy controls them tightly and treats them as a high-trust resource.

## At a glance

- Use privileged accounts only for admin tasks; use your normal account for everyday work.
- Protect these accounts with strong passwords, MFA, and ideally a hardware key.
- Never share privileged credentials, even temporarily.
- Log every use; privileged actions are reviewed closely.
- Report any sign of misuse immediately.

## Purpose

The purpose of this policy is to keep powerful accounts as rare, controlled, and audited as possible. A compromised privileged account gives an attacker broad power; limiting who has them and watching how they are used is one of the highest-value security practices.

## Scope

This policy applies to all privileged accounts, including administrator, root, service accounts, and domain admin roles, and to everyone who holds them.

## Key terms

- **Privileged account** is an account with power to change systems or reach wide data.
- **Admin tasks** are changes to systems, access management, or configuration.
- **Hardware security key** is a physical device that proves identity for sensitive access.

## Use them only when needed

If you hold a privileged account, use it only for the specific administrative tasks that require it, and use your normal account for everyday work such as email and browsing. This separation means that if your ordinary account is ever compromised through a phishing email, the attacker does not automatically gain administrative power.

The separation protects you:

- Daily compromise affects only daily access, not system control.
- Attackers can't escalate from a regular session to admin.
- Privileged accounts stay fresh and less targeted.
- Each account is reviewed separately.

## Granted sparingly

Privileged access is granted only to those who genuinely need it, often for a limited time and a specific purpose, and it is logged and reviewed closely. The aim is for powerful access to be the rare, controlled exception rather than something that sits unused on many accounts.

Sparse granting means:

- Few people hold these accounts.
- Holding them is flagged as high-trust.
- You must justify why you need them.
- They are reviewed frequently.

## Protect these accounts

Protect privileged accounts with strong, unique passwords stored in the approved password manager, and with multi-factor authentication, ideally a hardware security key. Never share a privileged account or its credentials, even temporarily, and never use it on an untrusted device.

Protection includes:

- 20+ character password, unique and complex.
- MFA always enabled, preferably a hardware key.
- Never saved in browsers or shared files.
- Never typed on untrusted devices.
- Regular password rotation (as policy requires).

## Do not bypass process

Do not use a privileged account to grant yourself or others access outside the proper request and approval process. The power of these accounts is exactly why their use must stay within the rules. If you no longer need privileged access, ask for it to be removed promptly.

Staying in process means:

- All access changes go through approval workflow.
- No emergency workarounds or back-channels.
- No granting access to circumvent policy.
- All uses are logged and auditable.

## Watch and report

Because privileged accounts are so sensitive, any sign of misuse is serious. If you see unexpected changes, unfamiliar privileged sign-ins, or anything suggesting a privileged account has been compromised, report it to the security team immediately so they can act fast.

Warning signs:

- Sign-ins at odd hours or from unfamiliar locations.
- Changes you didn't make.
- New accounts created suddenly.
- Access granted outside normal process.
- Configuration changes you don't recognise.

## Audit and review

Every privileged action is logged and reviewed. Logs show who did what, when, and why. Regular reviews confirm that holders still need the access and are using it properly. Being audited is part of holding these accounts.

## Scenarios

**You're an admin and need to reset a user's password.**
Use your privileged account. When done, log back to your regular account for email and browsing.

**You notice a privileged account signing in at 3am from another country.**
Stop what you're doing and report it immediately. This is a critical sign of compromise.

**You no longer need admin access.**
Ask for it to be removed. Don't just stop using it; have it formally revoked so it can't be reactivated by accident.

## Do's and don'ts

Do:

- Use privileges only for admin work.
- Protect with strong MFA.
- Log every use.
- Report misuse immediately.

Don't:

- Share credentials.
- Use privileged accounts for browsing or email.
- Grant access outside the process.
- Use on untrusted devices.

## Common questions

**Can I share a privileged account with a colleague temporarily?**
No. Request a separate account for them through proper process.

**Is MFA really necessary for an admin account?**
Absolutely. These accounts are targets; MFA is non-negotiable.

## Extended glossary

- **Elevation** is temporarily granting higher privileges for a task.
- **Audit log** records all privileged actions and who performed them.
- **Just-in-time privilege** grants power only for the moment it's needed, then revokes it.

## Quick reference

| Situation | What to do |
| --- | --- |
| Need to do admin work | Switch to privileged account; do the work |
| Back to normal work | Switch back to regular account |
| Sign-in looks wrong | Report immediately to security |
| No longer need privilege | Request removal; don't just stop |
| Colleague asks to borrow access | Decline; they need their own |

## Key reminders

- Separate accounts: privileged for admin, regular for work.
- Strong MFA always.
- Never share.
- Log and audit everything.
- Report suspicious activity immediately.

## Related policies

- Access Control and Least Privilege
- Multi-Factor Authentication
- Account Provisioning
- Logging and Monitoring
- Incident Reporting

## Privilege creep

Over time, people may accumulate more privileges than they actually need (privilege creep). Regular reviews catch this. If you notice you have access to systems you no longer work with, ask for that access to be removed. Less access = smaller attack surface if your account is compromised.

## Just-in-time (JIT) privilege

Some companies use just-in-time privilege: you request access temporarily, it's granted for the specific task, then automatically revoked. This is more secure than permanent access. If your company uses JIT, follow the process rather than asking for permanent access.

## Privileged access workstations

Some companies require privileged accounts to be used only on dedicated, hardened devices (a privileged access workstation, or PAW). If you hold a privileged account, you may be required to use a specific device or a specific network location to access it.

## Incident response with privileged accounts

If you hold a privileged account and notice suspicious activity, you're responsible for reporting it immediately. Privileged accounts are prime targets; unusual activity could indicate a compromise in progress.

## Separation of duties

Never consolidate power in one person. If you hold a privileged account, another trusted person should have the ability to override or revoke your access if you become unavailable or compromised. This is "separation of duties" — no one person has ultimate control.

## Training and certification

Holding a privileged account may require annual training or certification showing you understand the responsibility. Complete this training on time; it's a condition of holding the access.

## Incident investigation

If your privileged account is compromised, the investigation will be thorough and may examine months of logs. This is why logging every use matters: it lets investigators see what was actually done vs. what an attacker may have done.

## Summary

Privileged accounts are high-value targets, so keep them rare, protect them with strong MFA, use them only for admin work, log every use, and report misuse immediately. The separation between everyday and privileged work keeps both secure.
