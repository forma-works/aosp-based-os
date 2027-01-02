---
layout: guide
title: One agent for Home, apps and scheduled tasks
permalink: /agent-plan/
nav_order: 11.5
nav_title: Agent plan
---

# One agent for Home, apps and scheduled tasks

> “Put my departure time on Home. Open directions to the airport. Remind me to check in tomorrow.”

One conversation should let the owner customize the phone, do something now and schedule work. Each part needs its own destination, approval and evidence that it worked. Start with a fictional itinerary shared with Forma and a test clock. Let someone correct “tomorrow” to “tonight at seven” without changing the route or the Home card.

**Try it today.** Open [Ask Forma](../ask/) from Quick Settings, the remote viewer or Android’s text sharing menu. The sheet answers questions and can offer a specific app or Settings page to open after a tap. It knows the foreground app’s name when available. It can only read text the owner explicitly provides. Test the conversation and build the APK on a Mac, then check app switching on a fresh Android 17 emulator.

The [Android Home lab](../home-lab/#control-a-remote-phone) handles layout previews, local interactions and undo. Its native fallback keeps Settings accessible when a saved layout is damaged. Our [spoken requests](../spoken-requests/) used synthetic transcripts. System-wide recovery, microphone input, operating controls in another app and scheduled agent tasks are proposed work.

## What to build for

Use **Android 17** as the single development target for now. Run the same launcher on Cuttlefish and on the prospective shipping board once selected. Choose the release branch with the board supplier after checking driver support, security update commitments and recovery controls. Test microphones, speaker echo, battery use, wake gestures and reboot recovery on that board.

Today the [Home checks](https://github.com/forma-works/aosp-based-os/blob/main/.github/workflows/home.yml) run on Android 15 and 17. The live conversation and Reading jobs still use 15, and Home currently targets SDK 35. First reproduce those jobs and recording on 17. Test the target SDK upgrade separately so we can attribute behavior changes. Then move 15 to manual regression checks. Add another supported release only when a shipping device needs it.

## 1. Guarantee a way back

Build a native recovery path before giving scripts or tasks more authority. Reserve a boot-time hardware gesture outside the customizable interface. It must work offline, even if the launcher crashes, the agent stalls or a script hides a Settings entry.

Start built-in Home and Settings with customizations disabled. Block new runs, stop active workers and suppress queued actions across restarts. After unlock, offer restore, selective reactivation and an explicit option to remove all customizations. Keep personal data intact. Show any effects already committed elsewhere that recovery cannot reverse.

**Pass when** a tester can recover from a boot loop, a stalled script and a hidden control without a computer. Verify with a task due during recovery. It must stay paused until the owner resumes it.

## 2. Get the destination and the whole request right

In the [Home comparison](../research/#how-often-does-one-correction-work), the default author reached 61 of 84 requested screens with at most one scripted rewrite. Both authors missed all 12 compound layouts. Each passed only two of the [12 pairs with conflicting destinations](../research/#can-forma-identify-which-screen-to-change).

Start with typed input. For each requested change, record the intended result, target, timing and what must stay untouched. Ask which screen the owner means only when ambiguous. If the owner explicitly names YouTube, never substitute a Home checkbox called Shorts.

Show one editable preview. Group related layout edits into one save and flag unsupported parts before applying anything. Let the owner accept a smaller result explicitly. Preserve earlier decisions through corrections.

For the first experiment, keep the same model and compare the current single edit with a complete list of requested changes. Compile supported edits together using the existing recipe. Try “Put Tokyo time above Water, change the goal to eight, and keep my two glasses.” If the preview omits the clock, “Tokyo goes on top” should preserve the goal and progress. Run the saved cases for regressions, then let people choose their own words and one correction. Score a clarification as using that correction. Record first attempts, completed tasks, unsupported requests and plausible mistakes separately.

**Proposed targets** on fresh English and Spanish requests are 90% complete screens within one correction, at least 80% on compound layouts and 90% of destination pairs correct on both sides. Count refusals of supported requests as failures. Block release on a wrong-screen action or lost progress.

## 3. Make speech as dependable as typing

Hold a button to speak and release to submit. Show the words as they arrive. Let the owner edit the transcript or cancel before committing a change. Offer an explicit conversation mode with spoken replies, interruption and a visible microphone indicator. Keep typing available throughout.

Compare [GPT-Live-Transcribe](https://developers.openai.com/api/docs/models/gpt-live-transcribe) for streaming with [GPT-Transcribe](https://developers.openai.com/api/docs/models/gpt-transcribe) for completed turns. Try [GPT-Live-1.2](https://openai.com/index/introducing-gpt-live-1-2/) for conversation. Send the final request to the same planner used for typing. Keep provisional words from triggering actions.

Test English, Argentine Spanish, Italian and language switches with consenting speakers in quiet rooms and on noisy streets. Compare spoken and typed versions of the same tasks. Measure correct names, times and numbers, completion after one correction, interruptions, 95th-percentile delay and cost per completed task.

**Pass when** voice comes within five percentage points of typed completion in each language and interruptions never cause an unintended action. Agree on latency and operating cost limits before choosing a model.

## 4. Act once, then repeat under the owner’s control

Start with Android APIs and app intents. Use the selected itinerary’s structured data first. Allow an explicitly shared screen region to help interpret “this flight.” Keep screen content separate from instructions. Defer automated visual tapping. Explain what leaves the device before cloud processing and keep saved Home controls usable offline.

Keep a list of real tasks that failed because an app offered no usable action. Consider visual control only if people repeatedly need the same blocked tasks and a direct integration is impractical. First test on a disposable device whether an app update, a misleading dialog or an unexpected account switch causes the agent to stop safely. The remote lab viewer gives control to the human tester only.

| Request | What to verify |
| --- | --- |
| Put departure on Home | Preview the correct flight, date and time zone. Save, reopen and undo. |
| Open directions now | Verify the airport destination in the receiving test app. Report an unverified handoff honestly. |
| Remind me tomorrow | Confirm the exact local time and show the next run. Check delivery once across a reboot. |

Then try a weekly briefing. Give Tasks native controls for history, pause, edit and cancellation. Recheck access at every run. Wait for unlock when necessary and require confirmation before sending a message or buying anything. Show missed runs and prevent duplicate retries.

**Pass when** cancellation and revoked access stop the next run, time-zone changes follow the chosen schedule, and reconnecting or rebooting never duplicates an action. Test with synthetic accounts on disposable Android devices. Before expanding beyond the itinerary, check whether people still use the routine a week later and which parts they changed.
