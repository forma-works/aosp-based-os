---
layout: guide
title: Forma Developer Docs
nav_order: 10
nav_title: Overview
---

# Forma developer guide

Forma explores how people can change their phone by describing what they want. A small Luau script holds the behavior. Android decides which actions the script can take.

If you prefer to start with running code, [read the device model on Android](device-model/). The example takes one line of Luau. The chapter follows it through C++ and shows how to verify the result independently.

## Read in order

1. [Luau and Android](luau/) follows a request for quiet reading time from a gesture to a confirmed Android action.
2. [Editing routines over time](editing-routines/) explains how a later change can preserve an earlier promise, such as letting family calls through.
3. [Developing capabilities](self-improvement/) shows how to decide whether a failed request needs a new operation and how to measure the cost of a change.
4. [Reading the Android device model](device-model/) walks through the first verified operation and the experiment behind it.
5. [Verifying a visible change](visible-change/) changes one label, preserves another and compares pixel checks with a Codex review.
6. [Choosing a Luau abstraction](choosing-an-api/) tests three ways to edit the same title and explains why all three stayed experimental.
7. [From a spoken request to a script](spoken-requests/) follows two people who use the same words but need different things.
8. [Customizing an independent app](independent-apps/) compares two proposed ways to identify the right target as apps change.
9. [Two groups named Design](two-spaces/) follows the first Android comparison through a broken update and two attempts at repair.
10. [Who gets to add a capability?](capability-boundary/) tests what happens when the agent needs new information and when familiar labels become misleading.
11. [Discovering when a reader is safe](discovering-invariants/) asks why nine proposals passed their own tests and seven still read the wrong chat.
12. [Can Android tell when a chat is ready?](chat-readiness/) follows a tap through Android and tests what Forma can safely infer about a conversation.

## Look up a concept

The [Artifact API](artifact-api/) explains the proposed building blocks. Start with [events](artifact-api/events.html), [state](artifact-api/state.html), [UI](artifact-api/ui.html), [actions](artifact-api/actions.html) or [hosts and runtime](artifact-api/hosts.html).

## Work on the OS

The [workspace brief](project.html) gives project context. Use the [build guide](https://github.com/forma-works/aosp-based-os#build-and-run-android) to set up a machine. The [concept notes](concept-notes.html) describe the longer-term direction, and the [build notes](build-notes.html) record earlier experiments.
