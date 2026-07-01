# Reporting Security Vulnerabilities

A vulnerability is a weakness in a system that could be misused to cause harm, such as a misconfiguration, an exposed file, or a flaw in software. This policy explains how to report one you discover, whether inside the company or in its products.

## At a glance

- Report vulnerabilities to the security team, not publicly.
- Include enough detail for the team to reproduce and fix it.
- Don't exploit the weakness beyond confirming it exists.
- Never disclose details publicly before the team has fixed it.
- Good-faith reporters are protected and welcomed.

## Purpose

The purpose is to make sure weaknesses are reported to the right people quickly, so they can be fixed before attackers find them. Responsible reporting is a key security practice.

## Scope

This policy applies to vulnerabilities in company systems, software, products, and infrastructure, and to everyone who discovers them.

## Key terms

- **Vulnerability** is a weakness that could be exploited.
- **Exploit** is using a weakness to cause harm.
- **Responsible disclosure** means reporting privately before public disclosure.
- **Good faith** means reporting honestly without malicious intent.

## Report in good faith

If you notice a possible vulnerability, report it to the security team through the help desk or the security contact, with enough detail for them to understand and reproduce it. Reporting in good faith is exactly what the company wants, and it is welcomed rather than viewed as troublemaking.

Report vulnerabilities to:
- Security team (security@company.com or security contact)
- Help desk with "SECURITY" flag
- Dedicated vulnerability portal (if available)

## What to include

Describe what you found, where, and how you came across it, with steps to reproduce it if you can, and any screenshots that help. Clear details let the team confirm and fix the issue faster.

A good report includes:
- Clear description of the weakness
- Exact location (system, file, page)
- Steps to reproduce
- Expected vs. actual behaviour
- Screenshots or logs
- Your contact info (if internal)

## Stay within bounds

Do not exploit the weakness beyond the minimum needed to confirm it exists. Do not access, change, copy, or delete other people's data, do not disrupt services, and do not use the flaw for personal benefit. Going further can cause real harm and turns a helpful report into a serious problem.

What's OK:
- Verifying the vulnerability exists
- Documenting proof of concept
- Noting the scope of impact

What's not OK:
- Accessing other users' data
- Disrupting services
- Installing malware as a "test"
- Using for personal gain

## Do not disclose early

Do not share the details publicly, post them online, or tell people outside the company before the security team has had a chance to fix the issue. Early disclosure can hand the weakness to attackers while users are still exposed.

## Timeline

- You report → Security team investigates
- Security team develops fix (days to weeks)
- Fix is deployed (may take time)
- Public disclosure or advisory (after fix is live)

## No penalty for honest reporting

You will not be penalised for honestly reporting a flaw you found in the course of your work, even if you stumbled onto it by accident. Responsible reporting lets the company fix problems before attackers can use them, which protects everyone, so it is treated as a contribution, not a fault.

## Scenarios

**You notice a script error in the company website that exposes user IDs.**
Report it to security immediately with a screenshot, but don't access anyone else's data or tell anyone else.

**You find a config file with database credentials left visible on a server.**
Report it to the security team, don't read the whole file, and don't share it.

## Do's and don'ts

Do:

- Report discovered vulnerabilities promptly.
- Include clear reproduction steps.
- Work privately with the team.

Don't:

- Exploit the vulnerability further.
- Disclose publicly before it's fixed.
- Share details outside the company.

## Common questions

**How long do I wait before disclosing publicly?**
Let the security team set the timeline. Usually 90 days from report to fix to disclosure.

**What if the company doesn't fix it?**
Keep reporting. If unresponsive, seek external help or advisory bodies, but always try internal first.

## Extended glossary

- **Zero-day** is a vulnerability unknown to the vendor.
- **Patch** is the fix released to users.
- **Disclosure** is telling the public about the issue.
- **Proof of concept** shows the vulnerability works.

## Quick reference

| Do this | Not this |
| --- | --- |
| Report to security team | Post on social media |
| Include reproduction steps | Exploit the flaw further |
| Wait for fix | Disclose early |
| Work privately | Tell friends |

## Key reminders

- Report weaknesses to security, not publicly.
- Include enough detail to reproduce.
- Don't exploit beyond confirming.
- Wait for the fix before disclosure.
- Good faith reporting is welcomed.

## Related policies

- Incident Reporting
- Acceptable Use Policy
- Software Installation

## Severity levels

Vulnerabilities have severity levels:
- **Critical**: Immediate exploitation risk, affects many users
- **High**: Significant risk, limited exploitation
- **Medium**: Moderate risk, harder to exploit
- **Low**: Minor risk, limited impact

Your report should help the team assess severity.

## Proof of concept

A proof of concept shows the vulnerability works but doesn't exploit it further. It's useful for the team to reproduce the issue.

Example: "I accessed [system] without logging in by modifying the URL to [this]. The system showed me user data."

This proves the vulnerability without accessing sensitive data.

## Coordination with vendors

If the vulnerability is in third-party software, the security team coordinates with the vendor for a fix. This takes time. Be patient while the vendor develops a patch.

## Public disclosure timeline

Industry standard is 90 days from report to patch to public disclosure. This gives the vendor time to fix it while preventing attackers from exploiting it during the gap.

## Bug bounty programs

Some companies have bug bounty programs that reward people for finding vulnerabilities. Ask the security team if your company participates; you may receive a reward for reporting a significant vulnerability.

## What not to do

Don't:
- Access other users' data while testing
- Disrupt services
- Download code or files unnecessarily
- Attempt to exploit the flaw multiple times
- Share the vulnerability with others

## Legal protection

Reporting a vulnerability in good faith is protected. The company won't sue you or pursue legal action for responsibly reporting a flaw. This is true even if you accidentally caused the discovery (e.g., stumbled on it while testing something else).

## Complex vulnerabilities

If a vulnerability is complex and requires detailed explanation, the security team will work with you to understand it. Provide as much detail and context as possible.

## Summary

If you find a vulnerability, report it responsibly to the security team with enough detail for them to reproduce and fix it. Don't exploit it further, don't disclose publicly until it's fixed, and trust that honest reporting is welcomed.
