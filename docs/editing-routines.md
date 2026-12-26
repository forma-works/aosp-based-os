---
layout: guide
title: Editing routines over time
permalink: /editing-routines/
nav_order: 35
nav_title: Editing routines
---

# Editing routines over time

> **Owner** — Make it 30 minutes.
>
> **Forma** — Reading mode is already running. Should I extend this session to 30 minutes too, or just change future sessions?

One number can mean two things. The default controls the next session. The current session has its own end time. The question teaches the distinction when it matters. “Just future ones” tells Forma everything it needs.

This proposal builds on [Luau artifacts](../luau/). The examples describe intended behavior and have not been verified on Android.

## What should survive an edit?

A change can look right on the current screen and break a promise elsewhere. A rewritten timer might drop the family call exception. Changing one shortcut might change every shortcut that uses the same routine. A later model might never see the message that established the exception.

An **invariant** is something that must continue to hold across changes. Forma should carry those commitments forward even when the owner never names them. Someone who skips every explanation should get the same protection as someone who reads the code.

- **Platform constraints** apply to every version. A script cannot grant itself access. A timer may show “Quiet” only after Android confirms the change.
- **Owner decisions** stay in force within their agreed scope until the owner revises them. “Let family calls through” applies across all reading mode shortcuts.
- **Observations and guesses** help identify surprises. A button happens to be blue. That alone says nothing about whether it must stay blue. Preserve unrelated behavior without turning incidental details or existing bugs into permanent requirements.

## Teach through the thing being edited

Use the owner's words first. Introduce one distinction when it helps them predict an outcome. Use the same concepts for built-in behavior and custom scripts.

| Owner's question | Concept | Reading mode example |
| --- | --- | --- |
| What starts it? | Trigger | A clock gesture opens the controls. |
| When does it apply? | Condition | Only on weekdays. |
| What does it remember? | State and defaults | The current end time and the next session's duration are separate. |
| What do I see? | Presentation | Two shortcuts can display the same countdown. |
| What changes on my phone? | Action and authority | The script asks Android to change notification policy. Android can refuse. |
| What else uses this? | Scope and dependencies | Changing the shared routine affects both shortcuts. |
| What must still work? | Exception | Family calls must still get through. |

A direct edit gets a short preview. “Why both?” gets an explanation of the shared routine. “Show me how” gets a trace from the gesture through the handler to the Android response, with links to the relevant code when available. If the owner returns to short commands, go back to short previews. Honor explicit preferences such as “keep it brief” or “walk me through edits.”

Keep **What else changes?** and **How does this work?** available on demand. Never require a tutorial or infer a permanent skill level from one exchange. A material consequence belongs in the preview even when explanations are off.

## Choose abstractions that transfer

Keep the vocabulary small enough that understanding one routine helps someone change another. An owner can learn that several controls share one session and still have independent labels. That idea transfers from reading to workouts, cooking and media playback.

Before adding a Luau operation, try composing existing ones. Identify which part actually needs Android authority. Keep the recipe in Luau. For example, a reading routine can combine a deadline, a notification policy request and two views of the same state. A dedicated “start reading from tile” operation would tie together choices the owner may later want to change independently.

Test a proposed abstraction against a different task and an unexpected follow-up. Can a workout use the same deadline without requesting notification access? Can the tile show progress instead of time without changing the session? Prefer designs that handle both with fewer new concepts and narrowly scoped permissions. A single unrestricted command that hides dozens of special cases fails this test.

## Walk through a sequence

Assume the host can honor the family exception. Each row starts from the last accepted version.

| Owner request | Forma's response | What to check |
| --- | --- | --- |
| “Give me 20 minutes of quiet, but let family call.” | “Family calls will still ring. If I can’t keep that exception, quiet mode won’t start.” | Simulate refusal. No quiet session starts and the screen explains why. |
| “Put it in Quick Settings too.” | “Both buttons will control the same session.” | Start from one, stop from the other. There is only one timer. |
| “Make it 30 minutes.” | Ask the opening question if a session is active. The owner chooses future sessions only. | The original deadline survives. Both buttons start a 30-minute session next time. Family calls still ring. |
| “Hide the countdown on the tile.” | “The tile will still start and stop reading mode. You’ll still see the time in reading controls.” | Hide only the tile's text. Verify the timer and the other display still update. |
| “Actually, silence everyone.” | “That would silence family calls too. Just for this session, or for future sessions as well?” | Leave the exception intact pending an answer. For a temporary override, restore the exception next time. |

## The edit loop

1. Inspect the saved artifact, host capabilities, active state and other entry points. Flag discrepancies between recorded intent and observed behavior.
2. Describe the smallest change. Ask one concrete question when plausible interpretations have materially different consequences. Skip questions whose answers are already known.
3. Preview the affected surface and a short before-and-after example. Include effects a screenshot cannot show, such as a changed deadline or lost exception.
4. Check the new request and replay earlier commitments on the same candidate. Include failure, cancellation and another entry point where relevant. Report unverified effects. Keep the last working version if a required check fails.
5. Save decisions with the artifact version. Record scope, source, checks and superseded decisions. Offer undo and explain which live effects can be reversed. Restoring code cannot bring back a missed call.

### Prompt for the assistant handling an edit

> Read the current behavior and prior decisions before editing. Explain the change in the owner's terms. Preserve earlier decisions unless the owner changes them. If two interpretations matter, give one example of how they differ and ask which outcome they want. Keep explanations brief unless the owner shows interest. When asked why, trace the real behavior through the built-in or custom parts involved. Mark uncertainty. Never claim a check passed without evidence.

### What the test harness should remember

Keep a versioned record outside the chat. After the third turn, save this example alongside the earlier family-call and shared-session checks.

~~~yaml
decision: future-reading-duration
source: "Owner chose future sessions only on turn 3"
scope: "Reading mode, both entry points"
supersedes: initial-reading-duration
given: "A 20-minute session started at 09:00"
when: "At 09:05 the owner changes the default to 30 minutes"
expect:
  - "The active session still ends at 09:20"
  - "A session started from either button at 10:00 ends at 10:30"
~~~

Replay the conversation with a fresh assistant context midway through. Try both a terse owner and one who asks for implementation details. Both paths should produce the same behavior given the same decisions. Check that the terse owner can finish without a lesson. Use voluntary feedback from real people to assess whether they can predict the next edit's effects. Passing device tests alone cannot establish understanding.

Limit autonomous development to operations exposed to Luau. Test their effects across the whole phone. Record gaps that require runtime or permission model changes for separate review.

[Previous · Luau and Android](../luau/) · [Next · Developing capabilities](../self-improvement/)
