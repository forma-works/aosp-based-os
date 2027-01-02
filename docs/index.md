---
layout: guide
title: Forma developer guide
nav_order: 10
nav_title: Start here
---

# Develop Forma

Forma aims to let people change how their phone works by describing what they want. A saved customization can combine a screen, a gesture and an Android action. This guide shows where to implement each part and how to verify its effects.

## Architecture

Forma separates authoring from execution. The model helps create or revise an **artifact**, a saved interface and its behavior. When someone uses it, Luau handles events locally. An Android **host** renders the interface, checks permissions and asks the relevant service to act.

[Explore the architecture](architecture/) by following a reading timer from a double-tap to a confirmed Android policy change. The chapter distinguishes the proposed system from the standalone Luau experiments you can run today.

Try [Ask Forma](ask/) over an Android app or run the same conversation with sample app names on a Mac. The [agent plan](agent-plan/) follows a travel request through Home, app actions and reminders.

## Run your first check

With Git and Python 3, run the following in a terminal. If you already have the repository, start at its root and skip the first two commands.

~~~sh
git clone https://github.com/forma-works/aosp-based-os.git
cd aosp-based-os
python3 -B experiments/luau-device/readiness/audit.py
~~~

A successful exit means the recorded observations satisfy the audit. Open `experiments/luau-device/readiness/trace/observations.json` and compare Twins trials 2 and 3. Both show nine early. Only the second falls to two. A stable label can still be stale. This check uses saved data and needs neither a phone nor a model key.

## Choose a change

| I want to… | Start here | Check the result |
| --- | --- | --- |
| Ask from different apps | [Ask Forma](ask/) | Open a conversation from Clock and Settings, check each suggested destination and return |
| Create a local expense tracker | [Expense tracker](spending/) | Compare the cash and card subtotals after a follow-up |
| Build a customizable home screen | [Home lab](home-lab/) | Check preview, local taps, restart and undo |
| Run a Luau script on Android | [Read a device value](device-model/) | Compare raw bytes with Android |
| Change text on a real screen | [Edit a label](visible-change/) | Match the new title and unchanged detail, then reset |
| Add a native operation | [Extend the host](extend/) | Test valid input, rejection and a deliberately broken implementation |
| Turn a browser demo into a platform feature | [Port Reading](port-a-demo/) | Verify the trigger, policy, refinement and recovery independently |
| Change Settings or SystemUI | [Work on AOSP](platform/) | Preview a resource or deploy the module and reopen it |
| Change how a routine handles a new request | [Design an edit](editing-routines/) | Preserve earlier choices through undo and replay |
| Decide whether an app signal is sufficient | [Test a reader](testing/) | Reject stale or ambiguous targets |

## Choose the right interface

**Available in test hosts.** `device.model()` reads one Android property. The UI fixture also supports `ui.setText` on two labels owned by its test activity. The [Home lab](home-lab/) uses a reviewed Luau script to combine edits and a native launcher to handle taps locally. Only run trusted fixtures with synthetic data.

**Under design.** The [Artifact API](artifact-api/) describes how persistent routines could receive events, request actions and recover from failures. [Host boundaries](luau/) explains where to put new logic. Browser demonstrations simulate product behavior and have no Android authority.

Use the [research index](research/) to find comparisons, timings and limitations behind a design decision.
