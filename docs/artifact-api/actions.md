---
layout: guide
title: Actions
nav_order: 40
nav_parent: artifact-api
---

# Actions

An action is a request for a capability the host exposes. The host checks the arguments, permissions, and current device policy. Android or the owning app performs the operation and reports the result.

| Proposed request | Information to validate | What the artifact needs back |
| --- | --- | --- |
| Open Reading | The destination and whether it is available in this context | Whether the destination opened |
| Start a quiet period | Duration, notification policy access, and any requested caller exception | Confirmation with the actual end time, or a failure the screen can explain |

A caller exception is part of the requested behavior. If the device cannot honor it, the host should report that before enabling quiet mode. A partial result could silence a call the user wanted to receive.

An app could expose an operation through an Android intent without running Luau itself. A new combination of available actions can live in an artifact. Shipping a new system operation requires an update to the host or capability provider.

**Open design questions.** Define action result types, permission prompts, cancellation, and how timed settings behave if the user overrides them while the timer is running.

See [events](events.html) and [hosts and runtime](hosts.html).
