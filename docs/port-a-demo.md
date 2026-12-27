---
layout: guide
title: Turn a demo into an Android feature
permalink: /port-a-demo/
nav_order: 22
nav_title: Port a demo
---

# Turn a demo into an Android feature

Use Reading as a worked design exercise. The browser can show a warm reading screen. A real feature also needs to recognize the gesture, change notification policy, respect exceptions and recover after an edit. Implement those responsibilities independently.

Try the [Reading lab](../reading-lab/) first. The standalone Android activity exercises edits, denial and recovery with a simulated service.

## Write the acceptance test first

Take a saved request and one follow-up. Make the trigger, input, visible effect and protected behavior observable.

| Step | Stimulus | Assert |
| --- | --- | --- |
| Start | Load a clean test profile | Normal notifications and the built-in clock still work. |
| Create | Request 30 quiet minutes with family calls allowed | Preview the duration, exception and permission before taking action. |
| Trigger | Double-tap once while unlocked | One request reaches the service. Start the countdown only after confirmation. |
| Refine | Ask for larger type and a warmer screen | Text and tone change. The active deadline and family exception stay fixed. |
| Reuse | End the session and open it again with the model unavailable | The saved presentation and duration load locally. |
| Recover | Revoke access or disable the routine | Stop dispatch. Preserve a manual override and keep native controls reachable. |

## Build one layer at a time

**1. Reproduce the visual change.** Use the [label fixture](../visible-change/) to show a duration as a string and verify the untouched label. It cannot change type size, color temperature or Android policy. Keep these as explicit gaps in the test plan.

**2. Choose the host.** Use a test Settings destination to prototype the [button experiment](../luau/#first-experiment-in-settings). Keep SystemUI gesture recognition separate. During development, drive the button directly to isolate the handler from input routing. Define which surface owns recovery before importing scripts.

**3. Specify state transitions.** As a design sketch, keep an editable default separate from the active session. Use a request identifier to discard a late result after cancellation. A denial must leave the session inactive.

A start request moves the session from idle to pending. A confirmed grant makes it active. A denial returns it to idle with an explanation. Completion and cancellation both stop the timer.

An Android service owns the effective policy and end time. The UI can derive remaining time from the confirmed deadline. On resume, reconcile with the service before restoring the countdown. For an edit to the default, [test both entry points](../editing-routines/) without moving an active deadline.

**4. Gate a new operation.** Define the smallest request the host can validate. For this example the host must accept or reject the combination of duration and caller exception. Check current authorization immediately before dispatch. If the exception cannot be honored, reject the request without changing notification policy. Do not expose a generic settings writer.

**5. Deploy and rerun.** Use the [module workflow](../platform/) for native changes. Keep the host binary fixed for a script-only edit. Exercise rapid taps, a late acknowledgement, restart, permission denial and a user changing the setting during the session. Capture a before and after plus an unchanged control.

## Document the boundary

List the exact build fingerprint, host, command and observed behavior. Keep the browser example labeled as a simulation. Only mark an operation callable in the [host guide](../luau/#what-can-i-script-today) once its named host exposes it and the test checks the actual effect. Update the [proposed contract](../artifact-api/) separately when it changes.
