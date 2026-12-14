---
layout: guide
title: Hosts and runtime
nav_order: 50
nav_parent: artifact-api
---

# Hosts and runtime

Different Android components can expose different surfaces through the same versioned contract.

| Component | Proposed responsibility |
| --- | --- |
| SystemUI | Own status bar and other system surfaces, recognize gestures there, and enforce lock-screen and input-routing rules. |
| Settings | Host customizable screens and preserve access to existing Settings navigation and recovery. |
| Home | Offer a shortcut to a destination such as Reading. |
| Android services and apps | Own system data and operations. Expose supported capabilities through Android APIs or app interfaces. |

The proposed runtime runs Luau in an isolated worker with time and memory limits. The host validates the worker’s UI descriptions and action requests. An updated artifact should take effect without an OS rebuild or reboot. When an artifact fails, Android should be able to restore a built-in screen or a known-good revision.

The [first Settings experiment](../luau/#first-experiment-in-settings) focuses on rendering and updating a button, handling its tap, and recovering from an invalid or stalled script. Connections to device-wide services need their own tests.

**Open design questions.** Define version negotiation, capability discovery for generated scripts, and how the host rolls back an incompatible artifact.
