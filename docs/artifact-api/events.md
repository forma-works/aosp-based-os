---
layout: guide
title: Events
nav_order: 10
nav_parent: artifact-api
---

# Events

An event is a signal the host delivers to an artifact. The host recognizes and routes it. The script decides how to respond.

| Proposed event | Host | Information the artifact needs |
| --- | --- | --- |
| Control activation | Settings | Which control was tapped |
| Status bar gesture | SystemUI | Which configured gesture matched |
| Action completion | Host handling the request | Which request finished and its outcome |

For a double-tap on the clock, SystemUI owns the target region, recognition window, lock-screen policy, and conflicts with existing gestures. The artifact receives the match and can request that Reading open. A configurable gesture can expose parameters such as target region, duration, or movement when the host can recognize those safely. Pressure requires an input device with a usable pressure signal.

**Open design questions.** Define how events are ordered when they arrive close together, whether handlers run while a screen is inactive, and what happens to pending events when an artifact is replaced.

See [state](state.html) for what a handler can remember and [actions](actions.html) for what it can request.
