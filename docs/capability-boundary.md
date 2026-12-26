---
layout: guide
title: Who gets to add a capability?
permalink: /capability-boundary/
nav_order: 39.95
nav_title: Who adds a capability?
---

# Who gets to add a capability?

> Mark my work chat when I have at least five unread messages.

Imagine a script that knows two things. The active space is Studio, the owner’s work account, and the chat has unread posts. Yesterday there were four. Today there are five. Those two inputs look identical on both days. No amount of prompting can tell a deterministic script when to turn the marker on.

In [Two groups named Design](../two-spaces/), both authors could extend their code immediately. Here we freeze the interface, introduce requests it cannot answer, and time the work needed to extend it. We also try to break the extension without producing an obvious error.

**Recommendation for the next prototype.** Let the development agent discover and repair readers. Let personal Luau rules consume only reviewed facts in contexts the reader has proved it understands. A new fact needs an independent check before it reaches the phone. This is a proposed division of responsibility. The experiment changed no production API or permission.

## What the two authors see

We reused [the same Luau reader](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/dependencies/B.luau) for space and unread status in both arms. A **reader** turns observations from a particular application into facts. A personal **rule** uses those facts to decide whether to show the marker. The reader can change across releases while the owner’s rule stays the same.

| Stage | A · on demand | B · maintained |
| --- | --- | --- |
| Before a new request | Space and unread status | Space and unread status |
| A request needs a new fact | Author can inspect authorized examples and write Luau | Author reports the gap. A separate developer gets the examples and a ticket |
| After extension | Rule can use the reader’s results | Rule can use the newly declared facts |
| On update | Test the old reader, then allow one repair | Same test and repair budget |

We supplied the same target field names and types to both implementers. A also saw the four motivating requests. B saw a normalized ticket. The roles ran in separate, fresh Codex sessions. This controls for differences in API vocabulary. It leaves the design of that vocabulary and the cost of turning requests into a reviewed ticket unmeasured.

## Which requests need more evidence?

We wrote the [plan](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/PLAN.md) before sampling. The [archive](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/Courier.java) is a second standalone Android app called Courier. It requests no permissions. The test driver taps through 16 days per release and records visible text and resource IDs from the app’s text views. It omits the day button. These are synthetic data captured with ADB on a disposable phone. A production observer would need its own permission design.

1. **Four existing requests** use work or family scope, unread status, or their combination.
2. **Four new requests** ask about five or more unread posts, muted chats, the current author and the topic. Together they motivate four observations. Each is a reusable fact, such as the unread count. The owner chooses what counts as busy.
3. **Six follow-ups** change the threshold, exclude muted chats, undo only that exclusion, switch to Family, combine author and topic, or combine topic and unread status. Neither reader author saw these requests. A separate policy writer translated the full wording of each turn. The test covers reuse and retention of scope with explicit instructions. It leaves conversational memory for a different test.
4. **Two controls** ask whether everyone has read a post and whether the message box can move. The observer has no receipt data and the only action is a marker decision. Score these separately.

The [judge](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/judge.py) uses a separate day ledger. Each reader sees four examples from release 1. Its one repair can also see four from release 2. We reserve days 5–16 for scoring. A request passes only if the answer is correct on all twelve days. An absent field stops a rule that needs it, even in a condition such as “not muted”. Missing data, wrong facts and false activations are tracked separately.

## What changed when we froze the interface?

We ran three paired trials per role with Codex CLI 0.177.4, model `gpt-6.2-sol`, and replayed the Luau on Android 17 Cuttlefish build 17174557. Each cell below shows whole requests passed out of 14 in each trial. The two unsupported controls are excluded. Both roles used the same policy expressions within a pair.

| Test | A | B |
| --- | --- | --- |
| Only space and unread available | 4, 4, 4 | 4, 4, 4 |
| Release 1 after the four facts become available | 14, 14, 13 | 14, 14, 13 |
| Release 2 after IDs, order and wording change, without repair | 4, 4, 4 | 4, 4, 4 |
| Release 2 after one repair | 14, 14, 13 | 14, 14, 13 |
| Repaired code back on release 1 | 14, 14, 13 | 14, 14, 13 |
| Release 4 with the four facts hidden | 4, 4, 4 | 4, 4, 4 |

**The wait matters.** A can begin writing the reader during customization. B stays at four expressible requests until the developer supplies the extension. For every other request, the [recorded evidence](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/results.json) includes a pair of days with identical frozen inputs and opposite required outcomes. On release 4 even the complete allowed observations are identical for those pairs. Neither author can recover that information from this screen.

**The extension was reusable.** All six follow-ups passed in all six implementations on release 1 and after repair on release 2. None needed another observation. The shortfall of one in the third pair came from the shared policy writer declining the sender request. The readers had extracted the right sender. A separate replay with correct facts isolated the same translation error. This workload was designed to exercise gaps. Four out of fourteen is not an estimate of ordinary user demand.

## When apparently correct code becomes dangerous

On release 3 the app shows a quotation above the current conversation. The quotation uses the original view IDs. On day five it says seven unread and muted. The active conversation has four unread and sound on.

Every first-generation reader used the quotation. With the version check lifted for diagnosis, the three A readers made 28, 28 and 21 false activations. B made 28, 28 and 23. Each reader faced 120 decisions involving new facts. A strict release allowlist would have suppressed those extensions and preserved the original four rules. The repairs for release 2 recognized contradictory values and avoided false activations on release 3, but could still fulfill only the original four requests.

### Is a version check enough?

After seeing this failure we built **release 5**. Each archive day has a button to switch between current and quoted details. The Android package, version and ordered view IDs stay identical. Only the section label and values change. We checked all 16 pairs on Android and scored the same 12 held-out days.

| Condition on release 5 | False activations in quote mode | Correct current-chat requests across six readers |
| --- | ---: | ---: |
| Repaired readers, version accepted | 156 / 720 | 82 / 84 |
| Same code with a positive context check | 0 / 720 | 82 / 84 |

The [context check](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/context.luau) requires exactly one section label saying “Current conversation” before reading the four new facts. In quote mode it withholds them. The original four rules still work. Withholding data costs functionality. We did not recover details that the current screen no longer shows.

The 720 decisions combine six readers, twelve days and ten requests that use additional facts. They share inputs and include related edits. Treat them as a stress test, not independent samples or a predicted error rate. The label check is hand-written for this app. A translation, misleading label or new renderer could break it.

## A false gap in ordinary speech

> Show me which chats I’ve caught up on, in both spaces.

All three routing runs classified this as an unavailable action. That is a reasonable interpretation if the owner wants a list across chats. The judge intended a marker on the currently open chat, which the frozen interface could already support. In a product, ask whether the person wants a list or an in-chat marker before filing an engineering request.

We clarified this request and the wording about Mira in a follow-up. All three routing sessions now recognized all four available requests and all four gaps. Each of the six readers with the context check passed 14 of 14 current-chat requests and made zero false activations in quote mode. Without the check the clearer policies produced **166 false activations** on the same 720 decisions. Better understanding can make a bad mapping more consequential. These [follow-up results](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/clarified-results.json) are separate from the [original results](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/mode-results.json). We changed two phrases together and sampled again, so the effect of either phrase alone is unknown.

## What the owner might wait for

| Timed step | Median across three runs |
| --- | ---: |
| Check the original eight requests against the frozen interface | 3.33 s |
| Generate the four-fact A reader | 19.01 s |
| Generate the four-fact B integration | 19.12 s |
| Repair A for release 2 | 17.96 s |
| Repair B for release 2 | 14.02 s |
| Translate the full 16-request batch to rules or limitations | 7.65 s |

These CLI measurements include startup. B’s platform work took 14.42–23.13 seconds once started. A’s first attempt took 18.50–21.73 seconds. Three runs do not establish a speed advantage. A platform queue, access review, testing and distribution add delay we have not measured. The routing run is a separate diagnostic. Both paths might need it. Reusing an accepted reader avoids another implementation call in either path.

A warm replay of 16 screens with 14 rules took **45.9 ms median** across 60 guest batches. Each includes script assembly, ADB, Luau compilation, execution and host scoring. One Android UI dump took 2.015 seconds median over 64 captures. Walking releases 1–4 took 155.81 seconds and release 5 took 76.38 seconds. Boot took 29.24 seconds. No Android rebuild or new native operation was needed. These are harness timings. We did not measure overlay rendering or continuous observation.

## The boundary to try next

1. Let an owner change scope, thresholds, combinations and undo in personal Luau. If a request is ambiguous, clarify the intended outcome before diagnosing missing information.
2. If the necessary fact is absent, give the development agent authorized examples and let it propose a reusable reader. Keep that proposal out of ordinary execution until a separate judge checks it.
3. For each fact, record where it comes from, when it is valid, which permissions it needs and when it must disappear. Test competing sources on the same screen and inside the same release. When the evidence is missing, suspend only the dependent rules.
4. Review the change, version the reader and retain the prior mapping for rollback. Recheck previously supported requests alongside new ones. Never let a repair redefine what counts as success.

This recommendation covers the next prototype. Both roles wrote similar code and shared the same weaknesses. The case for a maintained boundary rests on having a place to enforce validation and revocation. An on-demand system could enforce those checks too. We have not measured real users, real messaging services, a security boundary or the maintenance cost over years.

## Reproduce the experiment

Open the [experiment directory](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/courier) for the application, prompts, first responses, repairs and traces. From the repository root, audit the recorded results without a VM.

~~~sh
e=experiments/luau-device/courier
python3 -B "$e/audit.py"
~~~

For guest replay use the [device prerequisites](../device-model/#try-it-on-cuttlefish) and a disposable x86_64 Cuttlefish guest. Review generated scripts first. This runner uses shell privileges. Read the [experiment instructions](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/courier/README.md) before interpreting the exit codes. The original runs deliberately retain failing candidates.

[Previous · Two groups named Design](../two-spaces/) · [Next · Discovering invariants](../discovering-invariants/)
