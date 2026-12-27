---
layout: guide
title: Forma architecture
permalink: /architecture/
nav_order: 11
nav_title: Architecture
---

# Forma architecture

A person should be able to describe a change once and use it a hundred times. Forma separates the work of **creating a customization** from the work of **running it**. A model helps turn a request into an editable program. When the person taps a control later, the phone should already know what to do.

> **Implementation status.** This chapter describes the intended architecture. The standalone Android experiments at the end of the chapter implement individual pieces. The browser simulator illustrates the experience with scripted examples.

## From a request to a saved routine

Consider a request that crosses several parts of Android.

> “When I double-tap the clock, open my reading controls. Give me a button for 30 minutes of quiet, but let calls from my family through.”

The clock belongs to the system interface. The button needs a screen. Changing which calls get through requires a system service. Forma needs a way to connect these components while letting each one enforce its own rules.

The proposed unit of customization is an **artifact**. It describes the interface, the values the routine needs to remember, and the logic that responds to events. The owner can revise one artifact without rebuilding Android. Several entry points, such as a clock gesture and a home-screen shortcut, can open the same routine.

<figure class="architecture-flow">
  <figcaption>How a request becomes repeatable behavior</figcaption>
  <div class="architecture-path">
    <strong>When you create or edit</strong>
    <ol>
      <li><b>Request</b><span>Describe the change and choose what context to share.</span></li>
      <li><b>Draft</b><span>The model proposes a screen and rules using available operations.</span></li>
      <li><b>Review</b><span>Inspect the behavior and required access. Save an approved revision.</span></li>
    </ol>
  </div>
  <div class="architecture-path">
    <strong>Each time you use it</strong>
    <ol>
      <li><b>Event</b><span>Android recognizes a gesture or tap and routes it to the saved artifact.</span></li>
      <li><b>Decision</b><span>Luau handles the event locally and requests a specific operation.</span></li>
      <li><b>Result</b><span>The host checks access, calls Android and displays the confirmed outcome.</span></li>
    </ol>
  </div>
</figure>

At creation time, the model needs to know which operations the device supports. It can propose a reading screen using those operations. If the device cannot preserve the family-call exception, the preview should explain the limitation and leave quiet mode off. An owner can then decide whether a different routine would be useful.

At execution time, the saved rules handle familiar events locally. A new request such as “Make it 45 minutes on Sundays” brings the model back into the editing process. An action that needs live data may still require a network connection.

## Where the code runs

**Android provides the platform.** Forma uses the Android Open Source Project (AOSP) as its base. The product configuration selects what goes into the system image. Cuttlefish is the virtual Android device used to build and test changes. The marketing simulator runs separately in a browser and has no access to the Android guest.

**A host owns an Android surface.** A host is the native component responsible for a screen or interaction. In the proposed design, SystemUI recognizes the clock gesture and checks lock-screen policy. Settings renders the reading controls. The launcher can offer a second entry point. Each host decides which events to expose and which controls an artifact can use.

**Luau expresses the routine.** Luau is the scripting language being evaluated for artifact logic. A handler can choose the duration for a Sunday, format a label or request a supported action. The intended runtime runs that logic in an isolated worker with time and memory limits. Native controls must remain reachable if a script fails or stalls.

**A binding connects a script to native code.** A binding makes a particular native function callable from Luau. A *capability* defines the operation available to the artifact, including its scope. A *permission* determines whether the operation is allowed for this user in the current context. A saved artifact can request a capability, but it cannot grant itself access.

The proposed [Artifact API](../artifact-api/) defines the contract between these components. [Events](../artifact-api/events.html) carry input into the script. [State](../artifact-api/state.html) supplies the values it needs. [UI descriptions](../artifact-api/ui.html) tell the host what to render. [Actions](../artifact-api/actions.html) ask the host to perform work that belongs to Android or an app.

## Follow one tap through the system

Assume the owner has opened Reading and taps **Start** at 09:00.

1. **Settings delivers the event.** The host identifies the active artifact and the control that received the tap. It can show that a request is pending.
2. **The handler computes the request.** Luau reads the saved 30-minute preference and includes the family-call exception. The two requirements travel together.
3. **The host checks the request.** It validates the duration, checks current access to notification policy and verifies that the exception can be honored. A permission may have been revoked since the routine was saved.
4. **Android applies the policy.** The responsible service determines whether the change succeeds. On denial, the host explains what prevented the action and keeps the countdown inactive.
5. **The screen reflects the result.** If the service confirms a 09:30 deadline, the UI derives the remaining time from that deadline. When the owner returns to the screen, the host checks the current policy again.

This last step matters when the owner changes a setting elsewhere. If they turn quiet mode off at 09:10, Reading should stop showing an active session. When the old deadline arrives, the routine must avoid overwriting a newer manual choice.

## Decide who owns each value

At 09:05 the owner says, “Make it 45 minutes.” Ask whether the change applies to the current session, future sessions or both. For **future sessions only**, the following values have different lifetimes.

| Value | Owner | Expected result |
| --- | --- | --- |
| Default duration | Saved artifact | The new revision contains 45 minutes. Both entry points use it. |
| Family-call exception | Saved artifact | The earlier choice survives the edit. The host checks it again at each start. |
| Pending request | Host handling the interaction | A late response from a cancelled request cannot reactivate the screen. |
| Active policy and deadline | Android service | The existing session still ends at 09:30. |
| Permission to change policy | Android, under user control | Editing, importing or restoring an artifact cannot restore revoked access. |

Undoing a revision and cancelling a running action are separate operations. Rolling back the artifact should restore the earlier default. Stopping an active session requires the host to ask Android to change the policy. The persistence format, migration rules and handling of in-flight events during replacement remain open design decisions.

## Trace the implementation today

Start with the smallest path that runs on a real Android guest. The standalone fixture in `experiments/luau-device/model.luau` contains one call.

~~~lua
return device.model()
~~~

In the same directory, `main.cpp` creates a fresh Luau VM and registers the device table. The binding in `device.cpp` accepts no arguments and reads one fixed Android property, `ro.product.model`. The caller cannot supply another property name. The runner in `verify.py` compares the result with an independent Android read. See [Run a script](../device-model/) for the commands and failure cases.

The [UI fixture](../visible-change/) adds another boundary. A call to `ui.setText("title", "3 new messages")` can update one of two labels in a test activity. A successful dispatch alone cannot tell you whether the pixels changed. The verifier checks the new title, the untouched detail and the reset. This fixture has no access to real conversations.

These hosts run trusted fixtures with ADB shell privileges. They do not provide a production sandbox, a persistent artifact store or a system-wide scripting interface.

## Separate a layout from its progress

The [Home lab](../home-lab/) implements a small version of the edit loop. An author proposes data edits. A trusted Luau recipe combines them with the current layout on the guest. Android checks the result, previews it and stores the approved screen. Android handles taps without an author connection.

A counter has an ID, a label, a goal and a live value. A goal edit carries the same ID. Only Android can attach the current count to it. Undo restores the previous goal and keeps intervening taps. This separation also keeps checkbox values out of the model context. Apps, Settings, review and recovery are host controls outside the editable layout.

## Keep records outside the editable layout

The [expense tracker](../spending/) adds a harder case. An entry must survive even if the person removes the entire chart. The layout holds a view of one local list. The launcher owns the list and the rate separately. Changing a grouping or undoing a layout only changes how Android presents that list. Removing an expense requires a separate confirmation.

The local author returns one action with named fields. Host code preserves unrelated settings and assigns stable identifiers. The Luau composition script receives the resulting public edits. Android validates its output independently and activates it only after Save. This limits what an incorrect model response can do. A valid proposal can still misunderstand a person, which is why the lab tests model replies and device behavior separately.

## Where to make a change

| If the requirement changes… | Start in… | Verify… |
| --- | --- | --- |
| Change a duration or preserve an earlier choice | [Artifact logic and revision tests](../editing-routines/) | The active session and unchanged preferences survive. |
| Expose one additional native value | [A narrow binding](../extend/) | Compare with an independent read and reject invalid arguments. |
| Recognize a new gesture or add a native control | [The Android host](../luau/) and [platform workflow](../platform/) | Check gesture conflicts, lock state and recovery. |
| Read information from another app | [Reader tests](../testing/) | Establish authorization, identity and freshness before displaying private data. |

Run the [Reading lab](../reading-lab/) to see the difference between an edited default and a confirmed deadline. Its test service can deliver a cancelled request’s response while another request is pending.

To implement the example in stages, follow [Port Reading to Android](../port-a-demo/). Start with a visible change in a disposable activity. Add gesture routing and notification policy separately so each failure has a clear owner.
