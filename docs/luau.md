---
layout: guide
title: Luau and Android
permalink: /luau/
nav_order: 30
nav_title: Luau and Android
---

# Choose an Android host

Put pure formatting and event decisions in Luau. Put access checks, Android operations and recovery in the host. Identify which parts of a request can run in a test fixture before adding a new binding.

**Verified on Android.** [Read the device model](../device-model/) or [update a visible label](../visible-change/) in the standalone Luau experiments. The Settings and SystemUI examples below describe proposed behavior.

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

The [Artifact API reference](../artifact-api/) breaks down the proposed contract for events, state, UI, and actions.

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

The [Reading lab](../reading-lab/) exercises the duration and session lifecycle in a standalone activity. The existing runner evaluates a revision and a test driver passes its value to Android. The button handler is native.

## First experiment in Settings

The first planned test is deliberately small. Can a developer change a button and its behavior without rebuilding Settings?

1.  Open a native Settings destination on Cuttlefish, Android’s virtual phone. Load a title and one button from a bundled Luau artifact.
2.  Import a revision that changes the button to “20 minutes.” Check that tapping it returns the new duration without reinstalling the app.
3.  Try an invalid script and one that stalls. Verify that Settings stays usable and that the default screen can be restored.

Passing this test would establish that a screen can be edited and recovered. Changing notification policy would need its own integration and device test.

## What can I script today?

**Home layouts.** In the [Home lab](../home-lab/), the existing runner evaluates a reviewed composition script. Its two local inputs are the current layout and a list of edits. It returns one versioned string describing up to eight cards. Supported kinds include clocks, counters, checks, notes and one expense report. [Card arguments and constraints](../artifact-api/ui.html#home-lab) are checked by Android. The script receives no live progress, app inventory or authority to launch apps. Saving and subsequent taps are native. This adds no global Luau binding.

**Expense example.** Use the [expense lab](../spending/) to render a payment chart. The recipe receives a public display specification, for example `EUR|payment|food:Food,ride:Transit`. It returns that field as part of a candidate layout. A purchase, a rate change or a confirmed expense undo is a private native event. Luau receives no transaction rows or callbacks from those controls. The launcher requests no payment or network permissions.

**Experimental composition.** [Compare three ways to update a title](../choosing-an-api/). In the Android replay fixture, `ui.onDraw` receives synthetic chat state. A handler can read the current composed label with `ui.read(key)` and write with `ui.setText(key, text)`. A `ui.bind(key, fn)` callback receives state. A `ui.transform(key, fn)` callback receives current text and state. Each returns text or nil to leave the label alone. The fixture accepts only title and detail. These Luau experiments grant no additional access to Android or other apps.

**Two verified operations in test hosts.** [`device.model()`](../device-model/) returns the model of the running Android guest. The UI fixture adds [`ui.setText()`](../visible-change/) for two named regions in a test app. The earlier product and Settings source review at revisions `1af605e` and `32e820e` found no built-in script entry point.

**Settings home and Dark theme**

Android layouts and resources define the interface. With scheduling disabled, both theme states use the English label “No schedule.” Use a resource overlay to preview a replacement or rebuild Settings to package it. The edit only changes the text.

**SystemUI**

The reviewed configuration uses the stock Android framework. We found no Forma bindings for events or actions.

**Device identity**

The product chooses a model at build time. The standalone host reads the running image, so a stock Cuttlefish guest can report a different model from a Forma build.

The product demos run in the browser. They illustrate the intended experience.

[Back to overview ↑](#choose-an-android-host)

[Next · Editing routines](../editing-routines/)
