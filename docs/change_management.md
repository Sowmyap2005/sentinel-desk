# Change Management

Change management is the controlled way that updates to important systems are planned, approved, recorded, and reversed if needed, so that changes do not cause outages or open security holes.

## At a glance

- Changes to shared or important systems go through the agreed process.
- A change request records what, why, who, the risk, when, and how to undo it.
- Significant changes are reviewed and approved before they happen.
- Always have a tested rollback plan.
- Record the outcome, and never make undocumented changes.

## Purpose

The purpose of this policy is to make sure changes to important systems are deliberate, visible, and reversible, so they improve things without causing outages or quietly weakening security. Most outages and many security gaps come from changes that were rushed, untracked, or impossible to undo. A light, sensible process prevents far more pain than it causes.

## Scope

This policy applies to changes to shared, production, or otherwise important systems, and to anyone who makes them. Routine, low-risk changes may follow a lighter path, while significant changes need fuller review, but the underlying principle applies to all of them.

## Key terms

- **Change** is any modification to a system's configuration, code, or setup.
- **Change request** is the record describing a proposed change.
- **Rollback** is the planned way to undo a change if it misbehaves.
- **Approval** is sign-off that a change can go ahead.
- **Emergency change** is an urgent change made outside the normal timing.

## When it applies

If your work involves changing a shared, production, or otherwise important system, use the agreed change process rather than making the change directly. Routine, low-risk changes may follow a lighter path, while significant ones need fuller review, but the principle is the same: changes to shared systems are deliberate and recorded.

Use the process when a change could:

- Affect a shared or production system others rely on.
- Cause an outage if it goes wrong.
- Change security settings or access.
- Be hard to undo without a plan.

## What a change request covers

A change request describes what will change, why, who is affected, the risk, when it will happen, and how to undo it if something goes wrong. Writing this down forces useful thought and gives others the chance to spot problems before they occur.

A good change request answers:

- What exactly is changing, and why.
- Who and what will be affected.
- What could go wrong, and how likely it is.
- When the change will happen.
- How it will be undone if needed.

## Approval and timing

Significant changes are reviewed and approved before they go ahead. Schedule changes at sensible times to minimise disruption, communicate them to the people affected, and make sure you have a tested rollback plan so you can recover quickly if the change misbehaves.

Good timing practice includes:

- Scheduling changes when they disrupt the fewest people.
- Avoiding risky changes right before busy periods or time off.
- Telling affected people in advance.
- Confirming the rollback plan works before you start.

## After the change

Once the change is made, confirm it worked as intended and record the outcome, including anything unexpected. This record helps everyone understand the current state of the system and makes future troubleshooting much easier.

After making a change:

1. Check that it did what it was meant to.
2. Watch for any unexpected effects.
3. Record the outcome, including surprises.
4. Roll back promptly if it misbehaves.
5. Close out the change request with a clear result.

## Avoid undocumented changes

Avoid making undocumented changes to shared systems, even small ones, because they are hard to trace when something later breaks, and an untracked change can quietly weaken security. Emergency changes are allowed when truly necessary, but they should still be recorded promptly afterward so the history stays complete.

Undocumented changes cause real trouble:

- They are hard to trace when something later breaks.
- They can quietly weaken security with no record.
- They leave others guessing about the true state of a system.
- They make troubleshooting slow and frustrating.

## Emergency changes

Sometimes a change must be made urgently, such as to close an active security hole or restore a failing service. Emergency changes are allowed, but they are not an excuse to skip the thinking. Make the change as carefully as the situation allows, keep a note of what you did, and record it properly as soon as the emergency has passed. The history should be just as complete for emergency changes as for planned ones.

## Why the record matters

The record a change process produces is not bureaucracy for its own sake; it is the memory of how a system got to its current state. When something breaks weeks later, that memory is often the fastest route to the cause. When a security review asks why a setting is the way it is, the record answers. Keeping it accurate is a small effort that repays itself many times over.

## Roles and responsibilities

- **Those making changes** follow the process, plan rollbacks, and record outcomes.
- **Reviewers and approvers** check significant changes before they go ahead.
- **System owners** keep their systems' change history accurate.
- **The security team** sets the standards and reviews changes for risk.

## Do's and don'ts

Do:

- Raise a change request for changes to shared systems.
- Prepare and test a rollback plan.
- Record the outcome, including anything unexpected.

Don't:

- Make undocumented changes, even small ones.
- Skip the rollback plan because a change seems safe.
- Leave an emergency change unrecorded afterward.

## Common scenarios

**You need to tweak a setting on a shared production system.**
Raise a change request, plan how to undo it, schedule it sensibly, and record the result, even if the tweak seems minor.

**An urgent fix is needed to stop an active problem.**
Make the emergency change as carefully as you can, then record it properly as soon as the emergency passes.

**A change you made caused an unexpected issue.**
Roll it back using your prepared plan, then record what happened so others understand and can avoid it.

## Common questions

**Isn't a change process just slowing me down?**
A light process prevents far more delay than it causes, by stopping outages and making problems quick to trace and undo.

**Do small changes really need recording?**
Yes. Small, untracked changes are a common cause of confusing failures later. A brief record is enough.

**What if I have to act in an emergency?**
Act, but record it properly afterward so the history stays complete.

## Putting this policy into practice

A simple rhythm keeps changes safe without much overhead.

1. Before changing a shared system, write a brief change request.
2. Note the risk and how you will undo the change.
3. Schedule it sensibly and tell affected people.
4. Make the change, then check it worked.
5. Record the outcome and close it out.
6. For emergencies, act carefully and record promptly afterward.

## Extended glossary

- **Production** is the live environment that real users depend on.
- **Configuration** is the set of settings that define how a system behaves.
- **Change window** is an agreed time for making changes with least disruption.
- **Backout plan** is another name for the rollback plan.
- **Change log** is the running record of changes to a system.

## Quick reference

| Situation | What to do |
| --- | --- |
| Changing a shared system | Raise a change request first |
| Significant change | Get it reviewed and approved |
| Before you start | Confirm a tested rollback plan |
| Change misbehaves | Roll back, then record what happened |
| Emergency fix | Act carefully, record promptly after |

## Key reminders

- Changes to shared systems are deliberate and recorded.
- A change request captures what, why, who, risk, when, and rollback.
- Significant changes are approved before they go ahead.
- Always have a tested way to undo a change.
- Record outcomes, including surprises.
- Even emergency changes get recorded afterward.

## Related policies

- Patch Management
- Logging and Monitoring
- Business Continuity and Disaster Recovery
- Access Control and Least Privilege
- Software Installation

## Summary

Change management keeps updates to important systems deliberate, visible, and reversible. Raise a change request, plan a rollback, time changes sensibly, and record the outcome. Avoid undocumented changes, and record even emergency ones afterward. The small effort produces a reliable memory of how systems got to their current state, which prevents outages and speeds up every future fix.
