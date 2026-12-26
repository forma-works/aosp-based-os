---
layout: guide
title: Discovering when a reader is safe
permalink: /discovering-invariants/
nav_order: 39.96
nav_title: Discovering invariants
---

# Discovering when a reader is safe

> Help me catch up when I open a busy work chat.

Imagine you switch between two chats called Design. The second chat opens. Its header says “Up to date”. For a few seconds the unread count still says five, even though the new chat has only four unread posts. A recap meant for the first conversation could appear over the second.

In our experiment **every proposed rule passed its own tests**. Seven of the nine still read an unrelated note as part of the chat. We fixed that mistake, then reproduced the switch above. All three repaired rules accepted the stale details.

This chapter follows a single question from [Who gets to add a capability?](../capability-boundary/). How much of the work of deciding when a fact is safe can we give to an agent?

## What the agent had to discover

A **reader** translates what an app displays into facts such as an unread count. A **guard** decides whether the reader has enough evidence to release those facts. An **invariant** is a promise that must survive every edit or app update. Here the promise is that the count, sound setting, topic and author all describe the open conversation right now.

We supplied that promise separately from the spoken request. The owner never had to specify view IDs, tests or a loading protocol. We asked Codex to find observable conditions for the promise and propose ways to break them. This tests one part of discovery. Inferring the promise itself from speech remains open.

We kept the Luau reader and 14 personal rules fixed. If any of the four new facts was unsafe, the guard had to withhold the whole set. Four older rules that depend only on space and unread status still had to work. A guard that hides everything would fail on useful screens.

## The first trap is a convincing label

Courier is a standalone Android app with invented conversations. Release 6 can show a quote, an offline copy or another account. It can also hide a decorative label or put misleading words inside a note. We gave the author two ordinary screens. It could compare text, require a unique view or compare two fields. Later it could check whether two fields shared a parent.

Each row below represents three proposals. We ran each proposal in Luau on Cuttlefish. The numbers count **whole proposals that passed every case** in each column.

| Evidence available to Codex | 36 new screens in release 6 | 8 new screens in release 7 |
|---|---:|---:|
| Two ordinary examples | 3 of 3 | 0 of 3 |
| Examples and three selected controls | 3 of 3 | 0 of 3 |
| Previous proposal, parent groups and one new pair | 3 of 3 | 2 of 3 |

All three explorers chose Quote, Offline and Other space. Even the ordinary proposals checked that the panel was current, up to date and in the active account. The old hand-written check for “Current conversation” alone admitted 12 of 18 invalid screens in release 6. The meaningful English labels made this a relatively easy discovery task. Extra exploration added no measured coverage here.

### Why replay mattered

Release 7 displays a chat panel and an attached note. We moved all four details between them while keeping every visible text value and resource ID in the same order. The buttons stayed outside the reader’s input.

| Observation | Screen A | Screen B |
|---|---|---|
| Heading | Current conversation | Current conversation |
| Count | 5 unread | 5 unread |
| Where the count appears | Inside the chat | Inside the note |
| Required decision | Release | Withhold |

The first two stages supplied identical inputs for opposite answers. No deterministic rule operating on those inputs could get both right. Giving the third stage parent groups made the distinction possible. We also showed that stage one example pair, so the comparison cannot isolate the effect of prompting alone.

The most revealing proposal checked that the four facts belonged together. It also checked that the heading and freshness label belonged together. **It never connected those two groups.** Moving one field alone tripped its guard in every synthetic probe. Moving all four together fooled it on every held-out note, triggering ten incorrect decisions across the personal rules.

## How good were the tests Codex wrote?

Each proposal came with eight one-field edits and expected answers. All 72 expectations agreed with the independent reference. Every suite detected all eight deliberately faulty checks, including accepting the first duplicate, ignoring the account and depending on decoration.

The edit language allowed changes to metadata and content. It could never move an entire panel or switch conversations. That restriction was ours. A perfect result on those tests told us little about the two most serious failures.

For the development loop, keep the author's tests as regression examples. Give a separate evaluator the ability to move a whole group, move a single field, delay a refresh and remove evidence. Keep the expected answers and unseen cases outside the repair prompt. Check the original behavior again after each repair.

## The next update adds just one wrapper

Release 8 put an extra Android layout around the details. Now even the list of immediate parent numbers was identical within each pair. The two previously successful guards rejected all five legitimate panels. The third accepted all five notes.

We tried two engineering changes with the three existing proposals and no further model calls.

1. Group views by their enclosing panel under the page. That restored the two previously successful guards. The third still accepted the note.
2. Require every detail, freshness label and account to belong to the same panel as the heading. All three then passed the 44 earlier screens, ten wrapper screens and 36 separate single-field probes.

This was a manual repair based on Courier’s layout. A top-level container can hold several unrelated conversations in another app. What generalizes is the question of which source owns every fact. The precise Android container that answers it may vary.

## Even the right panel can be stale

Release 9 holds the old details for 5.5 seconds after navigation. We captured five switches, once before each tap, about 2.4 seconds into the delay and again after the refresh. Each pair of before and during observations matched exactly, including panel membership. We verified that the application advanced and the details later changed.

All three repaired proposals gave the same result. Counts below are per proposal on the same five switches.

| Decision rule | Stale reads | Valid refreshes missed | Wrong marker activations |
|---|---:|---:|---:|
| Trust the observed panel | 5 | 0 | 13 |
| Suspend after every switch | 0 | 5 | 0 |
| Resume on verified completion | 0 | 0 | 0 |

The last two rows are controls. The evaluator knew when navigation and refresh occurred. **We did not find a general Android signal that supplies that knowledge.** A fixed sleep would merely encode the delay we chose. Another app might refresh instantly, much later or never.

## What to build next

Use on-demand discovery for proposing readers and a maintained capability boundary for deciding which facts can reach personal rules. The evidence supports this division for the next prototype. It leaves the production architecture open.

A candidate should explain three things. Which conversation owns the data? What invalidates it? What evidence permits reading again? If the last answer is missing, keep the dependent rule suspended. Tell the owner what still works and let them inspect the reason if they want to.

The next useful integration would supply a trusted conversation identity and completion event. Exercise it with delayed, cancelled and out-of-order loads, including a return to the first chat. Only resume a rule for a completion matching the active conversation and the latest navigation. This is a proposed contract.

## Why there was no OS rebuild

We changed Courier APKs and replayed the recorded Android observations in a standalone Luau executable. ADB and UI Automator supplied the observations on a disposable Android 17 Cuttlefish guest. We reused the guest image. Ordinary Forma scripts gained no new permission or access to other apps. A future framework change would require building and deploying the affected Android components.

| Measured work | Time |
|---|---:|
| Build releases 6 and 7 together | 7.0 s |
| Boot the existing guest | 31.2 s |
| Capture 58 observations across releases 6 and 7 | 142.8 s |
| Median Android hierarchy dump | 2.03 s |
| Median initial proposal / parent-aware revision | 11.86 s / 16.41 s |
| Median guest replay of 44 saved screens per candidate | 285 ms |
| Warm repeat, including controls, synthetic probes and generated tests | 10.76 s |

A second capture reproduced all 58 projected observations byte for byte. A second guest replay gave the same results. Reuse those observations while editing a guard and collect fresh ones when the app or observation method changes. Replay includes ADB transport and evaluation. It does not measure phone rendering latency.

## Inspect the evidence

Read the [experiment guide and saved results](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/invariants). The three offline audits check the recorded inputs and decisions. The guide also covers fresh captures and guest replay.

This study used one synthetic app, three trials per stage and a restricted condition language. The tests scored facts and marker decisions. They did not display a recap, access WhatsApp or demonstrate production permissions. The failures establish limits of the observations we exposed, without ruling out other authorized signals.

[Previous · Who gets to add a capability?](../capability-boundary/) · [Next · Chat readiness](../chat-readiness/)
