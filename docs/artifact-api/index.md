---
layout: guide
title: Artifact API
nav_order: 40
nav_id: artifact-api
---

# Artifact API

The Artifact API is the proposed contract between a Luau customization and the Android component that hosts it. An **artifact** describes an interface and the logic behind it. A **host** owns the Android surface, delivers events, renders the interface, and validates requests for system operations.

> **Design status.** These pages describe a proposed contract. For the source revisions checked and the current implementation status, see [What can I script today?](../luau/#what-can-i-script-today).

For working examples, see [Reading the device model](../device-model/) and [Verifying a visible change](../visible-change/). See [Choosing a Luau abstraction](../choosing-an-api/) for the comparison of text operations. The UI and actions below remain proposals.

## Start with an interaction

Imagine a person double-taps the status bar clock to open Reading, then taps a button for 20 minutes of quiet.

1. SystemUI recognizes the gesture and delivers an **event**.
2. The artifact requests navigation to Reading. Settings opens the destination and renders its **UI**.
3. The next tap asks Android to start the quiet period. The host checks whether the **action** is allowed.
4. The screen shows a countdown using confirmed **state** from Android.

## Reference

| Abstraction | Question it answers |
| --- | --- |
| [Events](events.html) | What happened, and what can the script learn about it? |
| [State](state.html) | What can the artifact remember, and who owns the current value? |
| [UI](ui.html) | What can the artifact ask the host to show? |
| [Actions](actions.html) | What can the artifact ask Android to do? |
| [Hosts and runtime](hosts.html) | Which component provides each surface, and how does execution stay bounded? |

Follow the [Luau guide](../luau/) for the authoring experience and the first planned Settings experiment.
