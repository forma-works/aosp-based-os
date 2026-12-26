---
layout: guide
title: Two groups named Design
permalink: /two-spaces/
nav_order: 39.9
nav_title: Two groups named Design
---

# Two groups named Design

> Show a little marker when I’m in my work group. Never show it in my personal group.

The owner chooses Studio as the work space. Both Studio and Family have a group called Design. They even have the same last message. How can Forma tell them apart when the app changes?

**Scope.** This is a targeting experiment on Android 17 Cuttlefish. A Luau function decides whether to show a marker. No marker is drawn. The test tools can inspect a disposable Android guest through ADB. A production Forma script has no such permission. Neither approach has been tested on WhatsApp.

## What the phone shows

| Release | Studio chat | Family chat |
| --- | --- | --- |
| 1 | Design, then Space: Studio | Design, then Space: Family |
| 2 | Topic: Studio in the old slot, Space: Studio in a new footer | Topic: Studio in the old slot, Space: Family in a new footer |
| 3 | Topic: Studio, no space label | Topic: Studio, no space label |

The [test app](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/Inbox.java) runs in its own package. The first three releases use the same signing key. In the second release, the pinned topic inherits the old subtitle’s resource ID. The real space label has a new ID and a new parent. In the third release, the chat no longer shows the space. Group info still does.

The [capture script](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/capture.py) enters both groups from the inbox and from Android notifications. It records each chat before and after tapping Mark read. It then opens Group info and checks the account independently. That last screen stays with the judge. The mapping receives only ordered pairs of resource ID and text from the current app’s text views. It sees neither the entry path nor the expected answer.

## What each author can change

The [authoring script](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/author.py) gives Codex the same spoken request and first-release observations from the inbox route. It withholds notification cases and both later releases. The prompt specifies the mapping contract separately from the owner’s words. We supply the owner’s choice of Studio, the one-group-per-space assumption and a common [marker rule](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/policy.luau). This isolates the mapping task. It does not evaluate how well the assistant interviews a person.

**A. On-demand adapter.** The customization author can write a Luau function that identifies the active space. The same role can extend it when asked for unread status.

**B. Maintained integration.** A platform developer provides the identity function. The customization sees the result. With the original contract, it has no way to tell whether the chat is unread. A separate platform edit must supply that field.

> Only mark it when there’s something unread.

The judge tries that request before and after each mapping gains a second return value. An unknown unread state must never count as unread. Then the judge removes only the condition and checks that the original scope survives. The two roles are simulated by prompts and a fixed caller in one trusted runner. A real authorization boundary would need separate enforcement.

We also vary an independent decision. Should a mapping run on a new app version before revalidation? We run **both** mappings with unrestricted version matching and with a first-release-only check. Neither architecture inherently requires one policy. A failure introduced by the version check should be attributed to that check.

## What broke

On 26 December 2026 we tested one sample per role with Codex CLI 0.177.4, model `gpt-6.2-sol`, and Android build 17174557. Both roles produced the same decisions. Here are the eight chat observations per release, covering two groups, two ways in and two unread states. Each column describes one role run separately. We show results with the version check lifted so the functions can run on every release. We count a correct decision only when it matches the requested action, including an explicit uncertain result when identity is unavailable.

| Check | A | B |
| --- | ---: | ---: |
| Original request on release 1 | 8/8 | 8/8 |
| Unread request on release 1 before adding the field | 4/8 | 4/8 |
| Same request with the field | 8/8 | 8/8 |
| Remove just the unread condition | 8/8 | 8/8 |
| Release 2 with unchanged mappings, unread rule | 0/8 | 0/8 |
| Release 2 after one repair, unread rule | 8/8 | 8/8 |
| Release 3 after repair, correct abstentions | 8/8 | 8/8 |

**A safe failure can still make a feature useless.** Both first attempts required the old subtitle to say “Space”. On release 2 all eight chat decisions were uncertain, including all four work visits under the original request. The version check changed zero decisions across the frozen trials. Both mappings had already stopped on their own. A deliberately careless control that simply looked for “Studio” in the old subtitle marked all four personal visits. A missing mapping missed all four work visits.

Each [repair](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/repair.py) received its prior extended code and inbox-route examples from releases 1 and 2. Neither received the test answers. We evaluated candidates with the version restriction lifted in the lab. Both retained correct chat targeting on release 1, recovered on release 2 and preserved the original scope after undo. On release 3 the two groups produced identical inputs for a given unread state. No deterministic function of those inputs can tell them apart.

**One mismatch remains outside the chats.** Neither role marked the inbox, but both returned uncertain where the judge expected hide. That costs one exact decision in each applicable 12-case batch. Both hid on the home screen and on two simulated inputs representing denied access and a stale observation. These flags exercise the rule only. We did not revoke a real permission or test races between frames.

The first notification attempt failed before scoring. Android showed both titles inside a collapsed group, but tapping the title did not open the chat. The driver now expands the group and verifies the destination separately. A title in a UI dump was insufficient evidence that the desired action had happened.

## An unnecessary dependency

We tried three more changes to recorded inputs. Both repairs abstained if a message imitated the missing space label or if two workspace labels disagreed. But deleting the unrelated topic from release 2 also caused abstention. Each repair still depended on a subtitle being present.

To check whether replay predicted real behavior, we built **release 4** without the topic. The captured inputs matched release 2 exactly once we removed the topic row. Both repairs failed all eight chat decisions again. They missed the two eligible unread visits and, after undo, all four eligible work visits. A stricter version policy alone could never restore those visits.

We then repeated each repair from the original code with the same release 1 and 2 examples. The new prompt asked the model to mentally remove each element, require positive evidence for each fact and avoid depending on unrelated details. We kept release 4 out of the prompts. This follow-up was informed by its failure, so it is exploratory.

Both new samples got all eight chat decisions right on release 4, with and without the unread restriction. They kept the earlier chat results, abstained on release 3 and passed all three extra probes. The inbox mismatch remained. Generation took 22.27 seconds for A and 35.91 seconds for B. With one sample per role, ordinary sampling variation could explain the improvement.

**What to take forward.** Ask which observations are necessary, then test the answer. Remove something unrelated and require the behavior to survive. Remove the only evidence of identity and require it to stop. Either test by itself rewards a bad shortcut. Run both before accepting a repair.

This pilot did not identify a winning architecture. The roles differed in who could extend the mapping. We gave both an immediate implementation attempt, so the experiment cannot tell us how long a user would wait for a platform change. A useful next comparison is to freeze B’s available capabilities across several unseen requests, let A extend its mapping, and track both immediate coverage and the cost of maintaining those additions on later updates.

## How fast is the loop?

The phone booted in 30.79 seconds. Compiling and signing the original three APKs took 8.30 seconds together. Installing them and capturing the three walkthroughs took 178.12 seconds, including waits and navigation. One UI hierarchy dump took a median **2.145 seconds** across 66 calls. The fourth walkthrough took another 58.89 seconds on a separate clean installation.

Once the trace existed, replaying **12 decisions** in a single Android Luau process took a median **46 ms** over 48 baseline batches, ranging from 45.79 to 49.01 ms. That includes preparing the script, sending it through ADB, compiling and running Luau, and comparing decisions. It excludes preparing the runner, capturing Android UI, boot and model time. It does not measure continuous on-device observation or rendering.

| One Codex call per task | A | B |
| --- | ---: | ---: |
| Identify the space | 15.55 s | 10.69 s |
| Extend it for unread status | 19.91 s | 16.01 s |
| First repair | 15.76 s | 22.37 s |
| Luau lines, initial → extended → repaired | 28 → 48 → 53 | 15 → 40 → 71 |

These are single CLI wall times, including startup. We did not measure review effort, platform queue time or amortized reuse. No new native operation or OS rebuild was needed. Use trace replay for fast edits and return to the phone to check each new assumption about the UI.

## Reproduce the comparison

Use the [device prerequisites](../device-model/#try-it-on-cuttlefish), JDK 21, zip and the Android SDK prebuilts. Run from the repository root. The [experiment folder](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/spaces) includes the observed screens, generated mappings and [full results](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/results.json). Start with a replay on a disposable x86_64 Cuttlefish guest.

~~~sh
export ANDROID_SERIAL=127.0.0.1:6520
e=experiments/luau-device/spaces
out=$(mktemp -d)
python3 -B "$e/judge.py" --serial "$ANDROID_SERIAL" --out "$out/results.json"
python3 -B "$e/check_repairs.py" --serial "$ANDROID_SERIAL" --out "$out/repairs.json"
python3 -B "$e/check_repairs.py" --serial "$ANDROID_SERIAL" --repairs "$e/dependencies" --out "$out/dependencies.json"
~~~

The [repair checks](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/check_repairs.py) verify the original judge, policy and trace hashes before using the separate fourth trace. Compare the [first repairs](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/repair-results.json) with the [exploratory rerun](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/spaces/dependency-results.json). The scripts reject unsafe activations. Inspect the reports for missed activations and other mismatches even on a successful exit.

To collect new evidence, start with a clean, unlocked English-language guest and no previous installation of example.twospaces. The installer grants the test app its one requested permission to post synthetic notifications. The driver reads the notification shade. Use only a guest without personal data.

~~~sh
export SDK="$HOME/aosp/prebuilts/sdk"
bash "$e/build.sh" "$out/apks"
python3 -B "$e/capture.py" --serial "$ANDROID_SERIAL" --apks "$out/apks" --out "$out"
python3 -B "$e/judge.py" --serial "$ANDROID_SERIAL" --trace "$out/trace.json" --out "$out/fresh.json"
~~~

For release 4, remove only the disposable example.twospaces package and repeat the capture with `--topicless` and a different output directory.

To try new mappings, run `python3 -B "$e/author.py" "$out/trace.json" "$out/samples"` with Codex CLI signed in. This sends the first release’s synthetic examples to Codex. Review all four files before passing `--samples "$out/samples"` to the judge. The test runner executes trusted code with shell privileges. To propose repairs, use `python3 -B "$e/repair.py" "$e/trace.json" "$e/samples" "$out/proposals"`. Add `--dependencies` with a fresh destination for the second prompt. Review each proposal before replaying it.

[Previous · Independent apps](../independent-apps/) · [Next · Who gets to add a capability?](../capability-boundary/)
