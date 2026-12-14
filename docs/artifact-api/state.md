---
layout: guide
title: State
nav_order: 20
nav_parent: artifact-api
---

# State

State is the data an artifact uses to render its interface and respond to events. The key distinction is who can change each value.

| Value in Reading | Owner | How the artifact uses it |
| --- | --- | --- |
| Preferred quiet duration | Artifact | Display the configured duration and pass it with the start request. |
| Selected panel or pending interaction | Artifact | Update the current screen in response to an event. |
| Whether quiet mode is active and when it ends | Android | Display the last confirmed result. Request changes through an available action. |

When the reader taps Start, the interface can show that a request is pending. It should show a countdown only once Android confirms the quiet period. If Android refuses the request or the user changes the setting elsewhere, the display should reflect the current system state.

**Open design questions.** Define which artifact values persist after dismissal or reboot, how state migrates when an artifact changes, and how the host refreshes system state after returning to a screen.

See [events](events.html) and [UI](ui.html).
