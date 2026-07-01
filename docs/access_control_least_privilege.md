# Access Control and Least Privilege

Least privilege means each person is given only the access they need to do their job, and nothing more. Keeping access tight limits the damage if any single account is ever misused, phished, or stolen, and it is one of the most effective security controls a company has.

## Purpose

This policy explains how access to systems and data is granted, reviewed, and removed, and what your part in the process is. The aim is to make sure people can do their jobs smoothly while keeping the company's overall exposure as small as possible. Good access control is mostly invisible when it works, quietly limiting risk in the background.

## Scope

This policy applies to all systems, applications, shared storage, and data owned or operated by the company, and to everyone who uses them, including employees, contractors, and interns. It covers everyday access as well as elevated or administrative access.

## Key terms

- **Least privilege** is the principle of granting only the access a role genuinely requires.
- **Standing access** is access that stays on an account permanently until someone removes it.
- **Just-in-time access** is access granted for a limited time and removed automatically afterwards.
- **Access review** is a periodic check that each person still needs the access they hold.
- **Privilege creep** is the slow build-up of unnecessary access as people change roles over time.

## At a glance

- You get only the access your role needs, and nothing more.
- Access is granted through a proper, recorded process, never set up by hand on the side.
- Extra access for special tasks is temporary and removed automatically.
- Access is reviewed regularly so unused permissions are stripped away.
- Found access you should not have? Do not use it; report it.

## The principle

The idea is straightforward: start everyone from the minimum and add only what their role genuinely requires. You should not hold standing access to systems or data outside your duties. This keeps each person's reach small, so that a single compromised account exposes only a slice of the company rather than everything.

## How access is granted

When you join or change roles, your manager requests the access that matches your duties, and IT grants it through the proper process. Requests are tied to your role so that access is justified and traceable. You should never set up access for yourself or others outside this process, even when it seems quicker.

The standard path for granting access is:

1. Your manager identifies the access your role needs.
2. A request is raised through the official process, with a clear reason.
3. The system or data owner approves the request where required.
4. IT grants the access and records it against your account.
5. The access becomes part of the next review cycle automatically.

## Temporary and just-in-time access

If you need extra access for a specific task or project, request it, and it may be granted for a limited time and then removed automatically. This just-enough, just-in-time approach means powerful access does not sit unused on accounts where it could later be abused. When the task ends, so does the access, without anyone having to remember to clean it up.

Just-in-time access is especially useful for:

- One-off tasks that need elevated permissions briefly.
- Short projects where access should not outlive the work.
- Administrative actions that are only occasionally required.
- Covering for a colleague for a defined period.

## Regular reviews

Access is reviewed on a regular cycle. During a review, managers and system owners confirm that each person still needs what they have, and anything unused or no longer appropriate is removed. These reviews catch permissions that quietly built up as people changed roles over time, which is a common and overlooked source of risk.

When you are asked to take part in a review, please respond promptly. Confirming what you still need, and flagging what you no longer use, takes only a few minutes and keeps the whole system accurate for everyone.

## Do not share or work around it

Never share your access with a coworker who lacks it; ask them to request their own through the proper channel. Sharing access hides who really did what and breaks the audit trail the company relies on during investigations. Likewise, do not use someone else's session or borrow their login.

Working around access controls, even with good intentions, causes real problems:

- It hides who actually performed an action.
- It spreads access beyond the people who were approved for it.
- It leaves permissions that nobody is tracking or reviewing.
- It can breach contracts or laws that require controlled access.

## If you find access you should not have

Sometimes mistakes happen and you can reach something outside your role. If that happens, do not use it; report it to the help desk so it can be corrected. Reporting over-broad access is helpful, not troublesome, and it closes a gap before it can be exploited.

## Roles and responsibilities

- **Employees** use only the access they are granted and report anything that looks wrong.
- **Managers** request appropriate access for their teams, avoid over-requesting, and take part in reviews.
- **System and data owners** approve access to their systems and confirm it during reviews.
- **The IT help desk** grants, changes, and removes access through the proper process.
- **The security team** sets the standards, monitors for misuse, and investigates concerns.

## Do's and don'ts

Do:

- Request access through the official process, with a clear business reason.
- Give back or report access you no longer need.
- Take part promptly when asked to review access.

Don't:

- Borrow or lend a login or session.
- Set up access for yourself outside the process.
- Keep using access you know is beyond your role.

## Common scenarios

**You move to a new team and still have access from your old role.**
Your old access should be removed as part of the change. If you notice it lingering, tell the help desk so it can be cleaned up.

**A colleague asks to use your access "just this once."**
Decline politely and ask them to request their own access. Sharing breaks the audit trail and is never the right shortcut.

**You discover you can open a folder full of data unrelated to your job.**
Do not browse it. Report it to the help desk so the permission can be corrected quickly.

## Common questions

**Why can't I just be given broad access to save time?**
Broad access makes your account a far more valuable target and increases the damage if it is ever compromised. Least privilege keeps that damage small.

**Does least privilege slow work down?**
Rarely. Most access you need is granted up front for your role, and temporary access for special tasks is usually quick to obtain.

**What happens to my access when I change roles?**
Access you no longer need is removed and new access is added, so your permissions always match your current duties.

## Why it matters

Tight access control is a quiet but powerful defence. Even if an attacker steals one account through a convincing phishing email, least privilege means they reach only a small part of the company's systems and data. That containment buys the security team precious time to detect the intrusion and shut it down before it spreads, turning what could be a major breach into a minor, recoverable event.

## Quick reference

| Situation | What to do |
| --- | --- |
| Need access for your role | Have your manager request it through the process |
| Need access for a short task | Request just-in-time access |
| No longer need some access | Report it so it can be removed |
| Found access beyond your role | Do not use it; report it |
| Colleague wants to borrow access | Ask them to request their own |

## Administrative and elevated access

Administrative access, which lets someone change settings, manage other accounts, or reach large amounts of data, is the most powerful and most carefully controlled kind of access. It is granted to as few people as possible, often only just-in-time, and its use is logged closely. If you hold administrative access, use it only for the specific task that needs it and switch back to your normal account for everyday work.

Good practice for elevated access includes keeping a separate everyday account for ordinary work, requesting elevation only when a task truly requires it, and never using administrative rights for routine browsing, email, or document editing.

## Access to data versus access to systems

Access is not only about which systems you can open; it is also about how much data you can see within them. A role might need to use a system without needing to see every record in it. Where possible, access is narrowed to the specific data a role requires, not just the application as a whole. If you can see far more data than your work touches, that is worth reporting.

## Onboarding and offboarding touchpoints

Access control connects closely to joining and leaving. When you join, your access is set up to match your role from day one. When you change roles, old access is removed as new access is added. When you leave, all access is removed promptly. Keeping these moments clean is one of the most important parts of least privilege, because leftover access from a previous role or a departed colleague is a favourite target for attackers.

## How to report an access concern

If you spot access that looks wrong, whether it is your own or someone else's, report it. You do not need to be certain there is a problem; flagging it is enough.

1. Do not use any access you believe you should not have.
2. Note which system, folder, or data is involved and how you noticed.
3. Contact the IT help desk through the official channel.
4. Let them investigate and correct the permission.
5. Confirm with them once it has been resolved if it affected your work.

## More common questions

**I think a former team member can still reach our files. What should I do?**
Report it to the help desk straight away. Access for people who have left or moved on should be removed promptly, and lingering access is a real risk.

**Can I keep some old access "just in case" I need it again later?**
No. If you need it again, it can be re-granted quickly. Holding unused access only increases risk for no real benefit.

## Putting this policy into practice

Least privilege is mostly about getting access the right way and giving it back when you are done.

1. Get the access your role needs through your manager and the proper process.
2. For special tasks, request temporary, just-in-time access.
3. Use only what you are granted, and never borrow or lend access.
4. Take part promptly when asked to review your access.
5. Give back or report access you no longer need.
6. If you can reach something beyond your role, do not use it; report it.

## Extended glossary

- **Permission** is a specific right to do something in a system.
- **Role** is a named set of permissions tied to a job.
- **Audit trail** is the record of who did what, which sharing access breaks.
- **Elevation** is temporarily gaining higher access for a specific task.
- **Recertification** is confirming during a review that access is still needed.

## Key reminders

- Hold only the access your job genuinely requires.
- Get access through the proper, recorded process, never on the side.
- Temporary access for special tasks is removed automatically.
- Never share, borrow, or lend a login or session.
- Report access that looks too broad, including your own.
- Least privilege keeps a single compromise contained.

## Related policies

- Account Provisioning and Deprovisioning
- Privileged Access Management
- Multi-Factor Authentication
- Logging and Monitoring
- Data Classification

## Summary

Hold only the access your job needs, get it through the proper process, give it back when you are done, and report anything that looks too broad. Least privilege keeps each account's reach small, so a single compromise stays contained instead of spreading.
