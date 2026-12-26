---
layout: guide
title: Can Android tell when a chat is ready?
permalink: /chat-readiness/
nav_order: 39.97
nav_title: Chat readiness
---

# Can Android tell when a chat is ready?

> When I open a busy WhatsApp group, show me what I missed.

You tap a group called Design. The unread count changes from six to nine. Android has drawn the new count, the screen has stopped changing and the app has told Android which conversation you opened. Should Forma show a recap?

In one of our tests, nine was correct. In another, it was a temporary preview. Four seconds later it became two. If the owner asked for a recap at five unread messages, those two cases require opposite decisions.

**Android can sometimes identify a conversation. It cannot generally certify that a particular app has finished loading the data for it.** Fortunately a recap of authorized notifications can be useful without reading the open chat at all.

We tested two synthetic apps on Android 17. We have no measurements from WhatsApp. The rest of this chapter separates what Android provides, what the experiment demonstrated and what Forma could build.

## Break the request into three questions

| Question | Evidence Forma would need |
|---|---|
| Which group is open? | A reliable identity scoped to the app, profile, account and current conversation. Names and pictures can repeat. |
| Do these rows belong to that group now? | Evidence that the relevant data has been bound to this visit. A new heading can appear before the old messages disappear. |
| Is this everything I missed? | A source with a defined unread boundary and coverage of the requested period. Even a correctly loaded viewport can omit older messages. |

A different feature may need fewer answers. A decorative border can follow the visible window. A private recap from one group appearing over another would disclose information. It needs a stronger decision rule.

## Follow the tap through Android

**Input and windows.** The system can observe a touch delivered to a window or a launch from a notification. A notification can identify the intended destination. The app can redirect to an unlock screen, show a different account or switch chats inside one activity. Use these events to withdraw an old card and start checking again.

**Frames.** [WindowManager and SurfaceFlinger](https://source.android.com/docs/core/graphics/surfaceflinger-windowmanager) arrange windows and present graphics buffers. A frame can contain a placeholder or perfectly rendered stale text. Even Android's [fully drawn startup measurement](https://developer.android.com/topic/performance/issues/launch-time) relies on the app to report usability. It is a launch measurement, with no promise about every subsequent chat selection.

**Accessible content.** A reader may see a title, message list, loading indicator or state description. [UiAutomation.waitForIdle](https://developer.android.com/reference/android/app/UiAutomation#waitForIdle(long,long)) measures silence in accessibility events. [UI Automator stability](https://developer.android.com/training/testing/other-components/ui-automator) measures a period without tree changes. Background work can continue through either kind of silence. In production, respect sensitive views, secure windows, app locks and the owner's actual grants.

**Work in progress.** Observing more framework calls could tell us that a TextView was updated, a list changed or a frame was submitted. An app can fill a row from a local preview and later replace it. A quiet network also fits a cache hit, a disconnected phone and a postponed request. None of those events alone tells us which data the app considers authoritative. Reading another app's private storage or process memory falls outside Forma's isolation model.

## The strongest identity lead is already in AOSP

An activity can call [setLocusContext](https://developer.android.com/reference/android/app/Activity#setLocusContext(android.content.LocusId,android.os.Bundle)) with an opaque identifier for the conversation. Android recommends reusing the same locus on its [shortcut](https://developer.android.com/reference/android/content/pm/ShortcutInfo.Builder#setLocusId(android.content.LocusId)). A [notification](https://developer.android.com/reference/android/app/Notification#getLocusId()) can carry a locus too. Android may also associate a [conversation shortcut](https://developer.android.com/reference/android/service/notification/NotificationListenerService.Ranking#getConversationShortcutInfo()) with a notification. A shortcut ID and a locus ID are distinct fields. Check their declared association before linking them.

We traced the path in the development checkout of Android 17, frameworks/base revision `94b4c163b7dfe5ce3607f7bb8456f9573f7de57d`. These line numbers refer to that revision.

| Source | What happens |
|---|---|
| `Activity.java`, line 1266 and `ActivityManagerService.java`, line 20289 | The activity announces its context. Android checks the caller and passes the activity token to the task manager. |
| `ActivityRecord.java`, line 6971 and `Task.java`, line 3503 | Changing the ID triggers a task information update. Sending the same ID again returns early in this path. Task information includes the top activity's locus. |
| `ShellTaskOrganizer.java`, line 1281 | The system shell tracks when a task's locus changes or becomes visible or hidden. An activity may still contain several panes. |
| `UsageStatsService.java`, lines 733 and 3343 | A separate path records non-null announcements. Queries filter these events for callers without the relevant system access. This is historical evidence. Clearing the locus does not produce a matching record here. |

The first place to investigate in Forma is the task visibility callback. A platform component could match a visible conversation with a known notification source and expose a short-lived, opaque reference to permitted code. The app decides whether to supply an ID, how specific it is and when to update it. A missing, ambiguous or stale association must remain unknown. A callback for the same conversation cannot distinguish two visits by itself.

## What the phone actually did

We reused [Courier 9](../discovering-invariants/) unchanged and built Twins, an independent app with pairs of equally named chats. A third, separately signed test APK injected taps, confirmed the destination control appeared, and waited for 500 ms of accessibility-event silence. It then read the visible count and compared its rendered pixels with a second sample at least 650 ms later. A late observation checked the eventual value.

All 13 switches kept the same accessibility window ID. The observer received no window-state change from the target app during those switches. The two early samples agreed on all 13, with no intervening content-change event. **Nine of those stable results were premature.** The median time from just before the tap to the idle check was 674 ms in Courier and 653 ms in Twins.

| Early decision | Premature reads among 9 pending cases | Missed reads among 4 ready cases |
|---|---:|---:|
| Release when events go quiet | 9 | 0 |
| Require two matching samples | 9 | 0 |
| Require the count to change | 2 | 2 |

The last rule looked excellent on Courier alone. It withheld all five stale counts. Twins exposed both ways it could fail. A different chat can have exactly the same unread count. A stale preview can also have a different count.

In four of the Twins cases we gave the app an explicit [state description](https://developer.android.com/reference/android/view/View#setStateDescription(java.lang.CharSequence)) on the count. It said Loading or Ready according to the actual data state. Requiring Ready withheld both pending values and admitted both valid ones. This was a cooperating control with known semantics. There is no reason to assume WhatsApp supplies an equivalent label.

### Did Android receive the conversation identity in time?

In a separate pass over four Twins openings, the app announced the target locus on navigation. We counted only the synthetic package's context events in the guest usage service. No identifiers were collected.

| Count before the switch | First check, about 2.4 s | Later check, about 6.8 s | New context events by first check / after it |
|---:|---:|---:|---:|
| 6 | 6 | 6 | 1 / 0 |
| 6 | 6 | 2 | 1 / 0 |
| 6 | 9 | 9 | 1 / 0 |
| 6 | 9 | 2 | 1 / 0 |

Android received an announcement in every case. The delayed updates generated no second announcement. The experiment counted events. It did not establish that any real messaging app publishes useful IDs or that its IDs match notifications. These are deliberately selected counterexamples, so the fractions describe the fixture alone.

## How Forma could deliver a recap

Start with a narrower promise the owner can understand, such as **“Summarize notifications I received from this group.”** A [MessagingStyle notification](https://developer.android.com/reference/android/app/Notification.MessagingStyle#getMessages()) describes messages supplied for that notification. A digest may miss muted, grouped, dismissed or hidden content. It cannot establish the app's complete unread history.

1. With explicit authorization, associate eligible notifications with a validated conversation key. Keep data local and minimal, deduplicate updates and respect deletion, revocation and lock state. Skip hidden or ambiguous sources.
2. Offer the recap from that notification on a Forma-owned surface. This avoids inferring which conversation is open in another app. Label the coverage and the source. Never silently substitute a notification count for an unread count.
3. For automatic display over an open chat, require independent confirmation of the current target. Invalidate the card on possible navigation, loss of eligibility, lock, profile changes or ambiguity. Give each visit a fresh token. Before displaying even a late summary, check the token, current target and permissions again. Discard results from previous visits, including a return to the same group.
4. If the feature actually needs on-screen rows, also require a verified source for those rows on this visit. An explicit integration or an app-provided [AppFunction](https://developer.android.com/ai/appfunctions) might supply it where available. Otherwise leave the feature unavailable and explain the limitation.

If the OS cannot reliably detect a switch, it also cannot guarantee the timely removal of a private overlay. Keep the recap on the owner's chosen Forma surface in that case.

## The decisive WhatsApp test

With consenting test participants and synthetic messages, start with metadata only. Compare a notification tap, normal in-app navigation, search, back, rapid switches and a return to the first group. Include duplicate titles, separate accounts, locked chats, offline loads and app updates. Compare each visible task's context to the expected group and the corresponding notification. Record matches, missing signals, wrong matches and time to invalidation. Do not retain raw IDs or chat text.

If the identity is absent, shared or late on a path, exclude that path from automatic private display. If the identity is reliable, test a notification-based recap without waiting for the chat's rows. Evaluate any promise about full unread history separately. This is the next research gate. No production API, app permission or OS image changed in this study.

[Inspect the runner, observations and offline checks](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/readiness)

[Previous · Discovering invariants](../discovering-invariants/) · [Next · Artifact API](../artifact-api/)
