---
layout: guide
title: UI
nav_order: 30
nav_parent: artifact-api
---

# UI

An artifact describes what to render using components the host supports. The host validates that description and renders it on the Android surface it owns.

The first planned Settings experiment needs a title and one button. The artifact would provide the button label and respond to its activation. A revised artifact could change the label from “10 minutes” to “20 minutes” without reinstalling Settings. The timer itself would require a separate Android action.

A host decides which layouts and controls it offers and preserves the interactions it owns. For Settings, that includes search, existing destinations, and access to recovery controls. If a description is invalid or a script stalls, a built-in screen should remain available.

**Open design questions.** Define the component schema, how labels and focus work, how screen updates preserve ongoing interactions, and how invalid descriptions are reported.

See [hosts and runtime](hosts.html) and [state](state.html).
