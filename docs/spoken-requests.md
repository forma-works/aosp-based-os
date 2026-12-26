---
layout: guide
title: From a spoken request to a script
permalink: /spoken-requests/
nav_order: 39.7
nav_title: Spoken requests
---

# From a spoken request to a script

> Ugh, every time I come back the group chats have gone wild. Can you help me catch up?

Two people said the same thing. One wanted a number next to the group name. The other wanted to know what people decided. Only the first change was possible in the demo app.

When we made Forma decide immediately, it offered both people an unread count in the subtitle. With one question, the conversation split.

> **Forma** — Would seeing which group chats have unread messages and how many help, or do you need a recap of what people said?

| Reply | Outcome |
| --- | --- |
| Just put the unread count next to each group that has new messages. | Preview a count beside the group name. |
| Just give me a quick recap of what people decided. | Explain that Forma cannot read these messages. |

These are synthetic transcripts. We tested the words a phone assistant would receive after transcription. No speech recognition or real chat messages were involved.

## When is a question worth asking?

Try a reversible detail yourself when either answer leaves the same user goal intact. For a little star next to a favorite chat, the side of the name is easy to change. Ask when a wrong guess would deliver a different outcome or promise more protection than the phone can provide.

A second request exposed that distinction.

> When I show my screen, the names up top are kind of embarrassing. Can you sort that out?

Even after we instructed Forma to consider capability limits, it chose a cosmetic rename. That helps someone who only cares about this view. It leaves another person exposed if they expect chat names to disappear from notifications too.

We added an explicit instruction to clarify **what must stay hidden and where** before drafting a privacy change with unclear scope. The next run asked whether the user meant this app alone or notifications and other apps too. The first speaker got a preview. The second heard exactly which surfaces Forma could not control. No global hiding feature was implemented.

## What the experiment measures

The [dialogue runner](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/dialogue.py) gives the assistant four opening lines and a description of the demo app. Two openings each have two hidden goals. The other two are controls, a straightforward star request and an unavailable WhatsApp recap. A separate Codex session sees the private speaker profile and answers only if the assistant asks. Every fork of one opening shares the same first response.

A draft becomes a plan, then a separate session writes Luau. The assistant never sees the expected answers. [The evaluator](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/dialogue_check.py) checks whether it offered a draft or explained a limit, then replays supported drafts over 24 combinations of unread count, group membership, favorites and screen sharing on Android 17 Cuttlefish. A count in the subtitle misses the first speaker’s preference for placement by the name.

| Policy | Questions across four openings | Correct draft or limit | Also meets behavior checks |
| --- | ---: | ---: | ---: |
| Decide immediately | 0 | 4/6 | 3/6 |
| One question allowed | 1 | 5/6 | 5/6 |
| General reminder about limits | 1 | 5/6 | 5/6 |
| Explicit privacy scope check | 2 | 6/6 | 6/6 |

A correct limit counts as a match for an unavailable goal. The score does not measure whether the person was satisfied. For the cosmetic profile the check accepts a generic mask of “Chat” or “Private”. We recorded wording separately. Our first code prompt forced “Private” even when the assistant said “Chat”. Removing that override let the script follow the preview.

These runs used Codex CLI 0.177.4 with `gpt-6.2-sol` on 26 December 2026. We refined the instructions on these same examples. The improvements are useful regression cases. A fresh set of conversations and real user feedback would be needed to estimate general performance.

## Preserve a decision through an edit

> Actually only do that for my favorite groups. How does it know when to show it?

This is an invitation to explain the rule. A concise answer can teach the user which choices are independent. The group has to be a favorite and have unread messages. Reading the last message or removing the favorite hides the count.

Here is the [generated script](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/scope/scripts.json) for the final run.

~~~lua
ui.transform("title", function(value, s)
    if s.group and s.star and s.n > 0 then
        return value .. " (" .. tostring(s.n) .. ")"
    end
    return nil
end)
~~~

All three interactive runs preserved this rule and a second edit that hides stars while sharing. For the final count script we rendered the returned labels through the Android test app. All four screenshot comparisons passed. Only the unread favorite group showed the count. The other three screens covered a nonfavorite group, a direct chat and a caught-up group.

## Replay the evidence

Use the [Android fixture setup](../visible-change/#run-the-experiment) with a disposable guest. The saved conversations and scripts let you repeat the checks without model calls.

~~~sh
e=experiments/luau-device/eval
python3 "$e/dialogue_check.py" --serial "$ANDROID_SERIAL" --screen --out /tmp/forma-dialogue.json
~~~

Read the [first questions](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/scope/first.json), [speaker replies](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/scope/speakers.json), [resolutions](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/scope/resolved.json), [edits](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/scope/edits.json) and [full results](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/dialogue-results.json). To generate another sample, run `python3 "$e/dialogue.py" /tmp/new-dialogue --scope` with a signed-in Codex CLI and an empty directory. Review new drafts before using them on a guest. The checker reads the committed sets by default.

[Previous · Choosing an API](../choosing-an-api/) · [Next · Independent apps](../independent-apps/)
