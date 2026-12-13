---
layout: default
title: Forma Developer Docs
permalink: /luau/
---

# How Forma plans to use Luau

[All developer docs](../)

Forma aims to let people describe a change to their phone, try it, and keep editing it. Luau is the scripting language we’re evaluating for the interface and the rules behind it.

**Current status.** The reviewed Android build exposes no verified Luau bindings. The examples below describe the design. [See what we checked.](#what-can-i-script-today)

## From a request to a routine

> “When I double-tap the clock, open my reading controls. Give me a button for 20 minutes of quiet. Let calls from my family through.”

The person holds a button, speaks, then releases it. Forma would translate the request into an editable screen and a set of rules. The preview should show what will change, when it will happen, and which permissions it needs.

Later, the owner could say “Make that 30 minutes.” Only the duration needs to change. Once saved, tapping the button should run the rule locally without asking a model to interpret the request again.

This example depends on gesture recognition, navigation, and a timed notification policy with caller exceptions. If Android can’t honor the exception, Forma should explain that before enabling quiet mode. A partial match could silence a call the owner wanted to receive.

## How Luau fits

We call a saved customization an **artifact**. It contains a description of a screen, the state it needs, and logic for responding to events. The Android component responsible for that screen is its **host**.

1.  **The host reports an event.** For example, Settings reports that someone tapped the reading button.
2.  **Luau chooses a response.** The script can describe a UI update or request an operation the host offers.
3.  **Android validates the request.** The host checks the arguments, permissions, and current device policy before asking the relevant service to act.
4.  **The screen reflects the outcome.** A countdown should appear only after the service confirms the timer started. If the request fails, the person should see why.

The proposed API is the vocabulary available to generated scripts. It covers UI components, events, state, and actions. Changing a layout or combining existing actions should only require an artifact edit. Adding a new Android operation requires a host update.

## What each Android host owns

These are planned responsibilities. Each host would expose a limited set of inputs and operations through a shared, versioned contract.

**SystemUI**

Recognize a gesture on the status bar clock, handle conflicts with built-in gestures, and decide whether the interaction is available while locked.

**Settings**

Render the reading screen, route button taps to its artifact, and preserve access to search, device settings, and recovery controls.

**Home**

Offer a shortcut to the same reading screen. A person could choose a home-screen tile instead of the clock gesture.

**Android services and apps**

Own the underlying operations and data. A notification service would enforce quiet mode. An app could offer a specific action through an Android intent.

## Permissions and recovery

The design calls for an isolated worker with time and memory limits. The host validates the UI and action requests it receives. Generated code gets access only to capabilities the host explicitly exposes and the device allows.

For a timed change, the system needs to know when to end it and what to do if the owner changes the setting manually. A preview should explain those effects. A broken or stalled script should leave a built-in screen available so the owner can recover.

## First experiment in Settings

The first planned test is deliberately small. Can a developer change a button and its behavior without rebuilding Settings?

1.  Open a native Settings destination on Cuttlefish, Android’s virtual phone. Load a title and one button from a bundled Luau artifact.
2.  Import a revision that changes the button to “20 minutes.” Check that tapping it returns the new duration without reinstalling the app.
3.  Try an invalid script and one that stalls. Verify that Settings stays usable and that the default screen can be restored.

Passing this test would establish that a screen can be edited and recovered. Changing notification policy would need its own integration and device test.

## What can I script today?

**Zero verified Luau capabilities** in the source reviewed at product revision `1af605e` and Settings revision `32e820e`. We found no entry point for running user scripts. This was a source review. No Luau script was executed on Cuttlefish.

**Settings home and Dark theme**

Android layouts and resources define the interface. With scheduling disabled, both theme states use the English label “No schedule.” Changing that label requires rebuilding Settings. The edit only changes the text.

**SystemUI**

The reviewed configuration uses the stock Android framework. We found no Forma bindings for events or actions.

**Device identity**

The product configuration sets the model name at build time. We found no script access to it.

The reading, cycling, ideas, and arcade demos run in the browser. They illustrate the intended experience. This reference will list callable APIs as their implementations are verified.

[Back to overview ↑](#how-forma-plans-to-use-luau)
