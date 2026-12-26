---
layout: guide
title: How Forma develops its capabilities
permalink: /self-improvement/
nav_order: 37
nav_title: Developing capabilities
---

# How Forma develops its capabilities

> “Hide the countdown on the tile, but keep it on the reading screen.”

If both displays disappear, what broke? The script may have stopped the timer. The host may have ignored a visibility change. Or the only operation available to Luau may hide every view of the timer at once. Only the last case suggests a missing capability.

**Proposed workflow.** The first milestone is one reproducible, timed change that a Luau script can exercise on Android. See [what has been verified](../luau/#what-can-i-script-today) before assuming a binding exists. The examples below are test designs.

## Two loops, one shared interface

In the **editing loop**, the assistant changes a person's artifact using the published [Artifact API](../artifact-api/). It keeps earlier decisions in force, explains consequences at the depth the person wants and verifies the result. [Editing routines over time](../editing-routines/) describes that conversation.

In the **development loop**, a coding agent tries realistic sequences of requests against that same interface on a test device. When several scripts run into the same limitation, the agent can extend an operation exposed to Luau, implement its Android side and test the original scripts again. The goal is for more new requests to work with the existing operations.

**Scope.** The agent can change operations, their bindings, tests and documentation. It can exercise the whole phone. Changes to the runtime, sandbox, permission model or privileged access need separate review. Keep experimental changes off the owner's phone. A failed request never authorizes a new permission.

## First prove the feedback loop

Start with the [Settings button experiment](../luau/#first-experiment-in-settings). Use a test screen, one button and a readout. Tapping the button asks the host to store a duration in screen state. Show the value the host confirms. No notification access or real timer is needed.

| Trial | Change one thing | Evidence to collect |
| --- | --- | --- |
| Baseline | Load a script that submits 20 minutes. | A tap produces one host event, one operation call and a confirmed value of 20 on screen. |
| Script edit | Reload a script that submits 30. Keep the host binary fixed. | Another tap confirms 30 without reinstalling the app. A duplicate handler fails the test. |
| Native edit | In a test build, correct a deliberately faulty binding that returns the previous value. Keep the script and assertions fixed. | Start from 20. The same tap must fail before the fix and pass after rebuilding and deploying the affected module. Check the loaded binary revision and the value read back from state. |
| Recovery | Load an invalid script, then restore the last working revision. | Settings remains usable. A tap again confirms 30 exactly once. |

Use a fresh starting state for each replay. Have the test runner drive the tap and compare the operation trace, actual state and visible result. A changed label alone cannot pass. A stale binary, a timeout or missing evidence must produce a failed or blocked run. Keep deliberate faults in disposable test builds only.

### Measure save to verdict

Start a monotonic clock when the runner sees the source edit. Stop when it reports the assertion result. Record build, deployment, host restart or reload, interaction and verification times separately. Keep the device booted for warm trials. Report cold setup, model time and full request-to-result time separately so a fast test cannot hide a slow workflow.

Run one complete pass first. Then alternate inputs or revisions for ten warm runs per path so cached output cannot pass by accident. Report the median, slowest run and failure count. Initial targets are a median under **2 seconds for script edits** and **30 seconds for a small native edit** on a warm device. These are starting hypotheses. Publish actual timings with the host, module and revisions. Optimize the slowest stage before adding more machinery.

Use a local Luau test with a fake host for quick logic checks. On Cuttlefish, build the smallest affected module using the [iteration scripts](https://github.com/forma-works/aosp-based-os#build-and-deploy-source-changes). Resource overlays can check appearance. A native change needs a rebuilt implementation and evidence that Android loaded it. Keep device checks on the build host so the browser or SSH client stays outside the timed path.

## Turn failures into reusable operations

1. **Write a scenario before editing.** Specify the initial phone state, user requests, observable outcomes, earlier promises, forbidden side effects and recovery steps. Keep the acceptance checks independent of the implementation. Reserve separate scenarios the developer cannot see during design.
2. **Try the public interface first.** Give the authoring assistant only the public operations and docs. Test tools can drive and inspect Android, but the script must achieve the result itself. If an existing composition works, save it as an example and regression test.
3. **Reproduce and classify the failure.** Fix a script mistake in the artifact. Correct misleading documentation. Repair an operation that violates its contract. Record environment failures separately. For a genuine gap, save the smallest failing example and what the script cannot express. Respect policy denials.
4. **Compare related gaps.** Group failures by what needs to vary independently. Compare composing current operations, extending one and adding a new one. Explain which other requests each design unlocks, what permissions it requires and what users would have to learn. Keep isolated recipes in Luau where possible.
5. **Implement and replay.** Change the smallest operation that closes the gap. Test success, denial, invalid input and recovery. Replay earlier turns, existing scripts and unrelated uses of the same operation. Update the public reference and identify the Android hosts actually tested.
6. **Evaluate on fresh requests.** Freeze the candidate API. Give a fresh authoring session the updated docs and unseen requests. Require it to solve them without platform edits. Keep failed cases, including timeouts. Once a case informs the implementation, move it to the regression set and replace it in future evaluations.

Save the scenario, starting state, source revisions, script, expected and actual results, timings and relevant traces with each run. Include a screenshot for visual assertions. Checkpoint after each scenario so another session can reproduce a failure without the original chat. Stop when the agreed time or retry budget is exhausted. Report unresolved gaps and restore the last working test state.

## What makes an abstraction useful?

A timer has a deadline. Several views can display it. Each view has its own presentation. A person who understands those three ideas can change one view without changing what the timer does.

| Candidate design | Test it against a follow-up |
| --- | --- |
| Hide the reading countdown on a tile | Would a workout timer require another dedicated operation? |
| Hide the timer everywhere | Can the reading screen keep showing the countdown? |
| Let a view choose how to display shared state | Can a tile show progress while the screen shows minutes, without duplicating the timer or requesting extra access? |

Prefer the simplest design that handles the independent changes. One unrestricted command can hide dozens of special cases. Count the choices and privileges an author has to understand as well as the number of operations. Preserve compatibility or propose an explicit migration for existing artifacts.

## Test a recap across app boundaries

Start with [the independent app comparison](../independent-apps/#the-smallest-useful-comparison). A neutral marker tests whether Forma can recognize the correct group before it handles any message content.

> “When I open a busy WhatsApp group, show me what I missed.”

Use a separate Android chat app with synthetic conversations for the first integration test. Give it its own package and process. The test runner can seed messages and know the correct answer. The artifact and its host must rely on the same permitted signals they would have for an independent app. Reading the fixture database or receiving a private test callback would hide the very gap this test should reveal.

1. **Recognize the context.** Seed two groups with the same display name. Open one from the chat list and the other from a notification. Can Forma tell which conversation is active? If it cannot, withhold the recap or let the owner select the source explicitly.
2. **Establish coverage.** Put a time change, a later correction and a direct question among ordinary chatter. Mute one group and omit some notification previews. Compare the messages actually available with the fixture. A summary of notifications must identify its limited coverage. Missing data must never become invented decisions.
3. **Present the result.** First use a deterministic summary so model latency and wording cannot mask UI defects. Show a private, dismissible Forma panel. Switch groups while the summary is pending, then lock the phone. Discard stale results and verify that nothing leaks into the other group or lock screen. Never send a message to the group. Rendering a card inside the app's message list is a separate capability that requires evidence of app support.
4. **Change the request.** Ask for mentions only, then switch from a panel to a user-invoked view. Preserve group isolation and dismissal. Evaluate real summaries separately against the known decisions and corrections. Measure time to first useful recap separately from developer iteration time.

A successful run demonstrates the mechanism against the tested app. To claim WhatsApp compatibility, repeat the checks on WhatsApp with a dedicated test account and consenting participants. Record the app version, device, permissions, observed signals and missing data. If authentication or access fails, mark that integration unverified. An explicit share into Forma can provide a useful fallback, but it does not satisfy automatic display on entry.

## Decide whether an operation belongs in the API

[Choosing a Luau abstraction](../choosing-an-api/) walks through the first runnable comparison. A scenario author supplies later requests. A designer freezes each alternative. Fresh authoring sessions use one contract at a time. An independent evaluator checks the same events against explicit promises. The first implementation automates script writing, replay and the review decision. People still choose the scenarios and designs.

Keep an operation **experimental** while comparing it with existing scripts and libraries. Advance it to **candidate** only when it solves independent requests with no broken commitments and the benefit justifies the extra concepts and privileges. Require human review before treating it as **stable**. When replacing a stable interface, **deprecate** it with a migration path and replay the old scripts.

A tie is useful. If a smaller interface reproduces every observed behavior, keep the library implementation and look for a case it cannot express. Record the counterexample before expanding the native surface.

## Evaluate conversations, not just final screens

[From a spoken request to a script](../spoken-requests/) tests when a single question separates a feasible change from an unsupported promise. Keep the simulated speaker’s preferences private and check the resulting script against the scope the person actually wanted.

Replay a sequence one turn at a time. Start a 20-minute reading session that allows family calls. Add a tile. Change future sessions to 30 minutes. Hide the tile's countdown. After each turn, check the active deadline, the family exception and every control introduced so far. Then explicitly change one earlier decision and check that only its agreed scope changes.

Repeat with a fresh chat midway through and with owners who ask for different levels of detail. Both paths should preserve the same decisions. Check whether the assistant surfaces consequential ambiguity and avoids unnecessary questions. Ask real people, optionally, to predict what the next edit affects. Simulated conversations alone cannot establish that people learned the model.

**Primary measure.** Of all held-out conversations attempted with a fixed API, how many pass every turn without a native change? Report blocked runs alongside failures. Compare versions using the same starting conditions and attempt budget. Track regressions, new concepts, privileges and latency separately. Reject permission violations or broken prior commitments regardless of the aggregate score.

[Previous · Editing routines](../editing-routines/) · [Next · First verified operation](../device-model/)
