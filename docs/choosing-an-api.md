---
layout: guide
title: Choosing a Luau abstraction
permalink: /choosing-an-api/
nav_order: 39.5
nav_title: Choosing an API
---

# Choosing a Luau abstraction

A chat called “Design” has three unread messages. One customization adds the count. Another marks starred chats. You want `* Design (3)`, even after opening another chat and coming back.

<figure class="api-example">
  <img src="../assets/composed-title.png" alt="Android fixture showing a star, Design and the count 3 above Open">
  <figcaption>All three designs produced the same Android screenshot.</figcaption>
</figure>

The [previous chapter](../visible-change/) checked that a label changed. Here we ask a harder question. **What does the next author need to know to change it again without losing someone else’s work?**

## Three ways to add a count

The app supplies its original title in `s.title`. The current title may already include a star. On every redraw the host starts with fresh app text, then runs the active customizations in order. This prevents a count from accumulating on successive frames.

**Write the label.** The script chooses when to read and write. A bare write disappeared on our next simulated host redraw, so the fair comparison gives the setter a draw event too.

~~~lua
ui.onDraw(function(s)
    ui.setText("title", ui.read("title") .. " (" .. s.n .. ")")
end)
~~~

**Bind a value.** The author declares the destination once. The host calls the function at every draw. Returning nil keeps the current value. A binding can use the original app state or read what previous layers produced.

~~~lua
ui.bind("title", function(s)
    return ui.read("title") .. " (" .. s.n .. ")"
end)
~~~

**Transform the incoming value.** The host passes the text so far. The author can decorate it without a second lookup. Returning a constant can still discard previous edits.

~~~lua
ui.transform("title", function(value, s)
    return value .. " (" .. s.n .. ")"
end)
~~~

These are experimental Luau interfaces over a synchronous fixture. Binding here means reevaluating on each event. There is no dependency tracker. Both regions accept 1–80 printable ASCII bytes. No new native operation or permission was added.

## How to run a design review

1. **Write a user story and the promises to preserve.** Have a scenario author specify what should change, what must stay fixed and what later requests may override. Keep the event traces and expected answers away from the script author.
2. **Freeze the competing contracts.** Give each fresh author the same request, state, time budget and tools. Start with existing operations and reusable Luau helpers. Retain the first attempt, including failures. Reveal one follow-up at a time.
3. **Replay the whole history.** A conversation passes only when every turn passes every event. Check unrelated labels, withdrawal of access and removal of a layer. Run separately authored scripts together in both orders. Count missing runs separately and refuse promotion on incomplete evidence.
4. **Challenge the apparent winner.** Remove one supporting capability, try to express the interface in a library and test a stronger invariant. Keep these probes separate from the original score. Investigate whether a failure belongs to the prompt, script, host, or contract.
5. **Decide what deserves a native implementation.** Prefer the smallest design that preserves behavior and permissions. A library that reproduces every trace removes the current justification for another native operation. A broken promise blocks promotion regardless of the pass rate. Human review decides whether to stabilize a candidate. Keep old scripts as regression cases and reserve new scenarios for the next round.

In this first version a human-directed experiment supplies the candidate interfaces and synthetic requests. Codex authors the scripts. A Python evaluator checks the resulting Luau traces against independent expectations. A separate [review step](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/review.py) flags regressions, order dependence, exposure in a second region and redundant native proposals. It cannot change the API.

## What happened on Android

On 26 December 2026 we ran the pinned Luau runner on Android 17 Cuttlefish, x86_64 build 17174557. Codex CLI 0.177.4 reported model `gpt-6.2-sol`. Each API received one batch of 20 independent prompts and three batches of five conversation turns. Each batch used a fresh read-only session with a 180-second ceiling. Later turns included the earlier requests and previous script. All 12 batches completed, producing 105 scripts without repairs.

| Check | setText | bind | transform |
| --- | ---: | ---: | ---: |
| Independent requests | 20/20 | 20/20 | 20/20 |
| Complete three-turn conversations | 5/5 | 5/5 | 5/5 |
| Ordered pairs of scripts | 16/16 | 16/16 | 16/16 |
| Screens for the star and count pair | 9/9 | 9/9 | 9/9 |
| Median single-request source bytes | 86 | 79 | 98.5 |
| Median 15-event replay | 46.00 ms | 45.98 ms | 46.03 ms |

For example, one conversation asked for a count on every title, then limited it to groups, then suppressed zero. Each revision saw 15 events, including zero and nonzero counts, repeated draws, switching chats, permission changes and layer removal. The judge compared both strings after each event.

Replay time includes ADB, launching Luau and checking the returned trace. It excludes authoring, build, installation and screenshots. Those tiny timing differences are uninformative. Source size includes whitespace and is a weak proxy for effort.

The events are synthetic. We rendered one composed sequence per API through the existing two-label Android fixture and compared actual screenshots to independently driven reference frames. This tests the final text. It does not test a live subscription to a third-party app, flicker during intermediate writes or process death. The cases were hidden from the authoring sessions. Their designer knew the APIs. Reusing the published cases measures regression performance.

## Where the designs diverged

**Who supplies the text so far?** We replayed the same scripts with `ui.read` restricted to original app text. The setter and binding passed **4 of 16** pairs each. The transform passed **16 of 16** because its argument still contained earlier edits. This deliberately changed the read contract. It shows what these scripts depended on, without establishing that a different author could never solve the same requests.

**Does Android need another primitive?** We implemented both higher-level APIs as [Luau helpers](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/library.luau) using only the draw event, current read and setter. Each matched its original output in **51 of 51** traces across 20 requests, 15 turns and 16 pairs. For now, keep both as experiments. A transform is a useful default for decoration. A binding is convenient for replacing a value owned by the script.

**Can an ordinary customization enforce a promise?** We added a stronger rule after the first comparison. While sharing, the title must be exactly “Private”. Four decorations ran before and after the mask. All three designs passed only **4 of 8** orders.

| First layer | Second layer | Final title |
| --- | --- | --- |
| Add count | Mask | Private |
| Mask | Add count | Private (49) |

A final host rule fixed all eight title checks for each API. Yet a script could still copy the original title into the lower label. That failed for all three designs. Controlling one output cannot guarantee confidentiality when scripts retain the original input. We would need to define what data scripts can receive while sharing and which outputs are covered before making such a promise.

**Decision.** Keep all three experimental. The most useful shared contract in this run was a fresh base value, an ordered current value and a defined redraw lifecycle. The next comparison should test changing the inputs available to scripts during sharing, including values saved before sharing began.

## Reproduce the comparison

Use the [fixture setup](../visible-change/#run-the-experiment) on a disposable Android guest. Install the app once. From the repository root, replay the reviewed scripts without invoking a model.

~~~sh
e=experiments/luau-device/eval
python3 "$e/score.py" --serial "$ANDROID_SERIAL" --out /tmp/forma-eval --screen --probes
python3 "$e/review.py" /tmp/forma-eval/results.json
~~~

The second command exits with status 1 for the recorded run because every candidate is on hold. Inspect the [recorded results](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/results.json), [event cases](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/cases.py), [scripts](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/samples) and [authoring prompts](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/author.py).

For new samples run `python3 "$e/author.py" /tmp/new-authors` with a fresh directory and a signed-in Codex CLI. Review generated code before using `--samples /tmp/new-authors` with the scorer. The runner is for trusted fixtures only. Draw permission in this experiment is a simulated flag, and the runner operates with ADB shell privileges.

[Previous · Verifying a visible change](../visible-change/) · [Next · Spoken requests](../spoken-requests/)
