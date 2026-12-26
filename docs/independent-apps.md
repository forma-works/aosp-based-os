---
layout: guide
title: Customizing an independent app
permalink: /independent-apps/
nav_order: 39.8
nav_title: Independent apps
---

# Customizing an independent app

> When I open a busy group, help me catch up.

Imagine two groups called “Design”. One is planning a surprise party. The other is discussing a client. A beautiful recap shown in the wrong conversation is a serious failure, even if every screenshot looks plausible.

**Research direction.** Read [Two groups named Design](../two-spaces/) for the first measured comparison on a synthetic app. See [Who gets to add a capability?](../capability-boundary/) for the follow-up with a frozen interface and a proposed boundary for the next prototype. Neither architecture below has been selected or verified against WhatsApp. The first question is whether Forma can tell which conversation is open using only information it is allowed to see. Summarization can wait.

## What we know so far

In [the visible change experiment](../visible-change/), we wrote the Android app ourselves. Its activity accepts a region name and text. In [the API comparison](../choosing-an-api/), the test harness supplied chat state and replayed the resulting labels on that app. [The spoken request trial](../spoken-requests/) tested whether an assistant could learn which outcome a person wanted. None of these experiments established that another app exposes the same information or accepts the same changes.

The distinction matters for both designs. Android makes [accessibility nodes](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo) immutable when delivering them to an accessibility service. A service can request supported actions. Seeing the bounds of a picture does not give Forma a general way to change its shape. A [window-attached accessibility overlay](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService#attachAccessibilityOverlayToWindow(int,%20android.view.SurfaceControl)) illustrates how a service can add its own content. That is different from moving the app’s search bar and making its layout reflow. These are technical reference points. No permission or use of an accessibility service is assumed.

For every request, separate four questions. What can Forma observe? Can it identify the right target over time? Can it perform the requested change? Can it undo the change cleanly? Record which steps work through authorized Android mechanisms, which would need an app integration or AOSP work, and which remain unsupported.

## Who can add a missing capability?

### A. Discover an adapter while authoring

The authoring agent can inspect authorized observations and write reusable Luau that maps them to concepts such as a group picture or an active conversation. That mapping is an **adapter**. The personal customization says what the owner wants. The adapter holds the app-specific knowledge.

For “make group pictures square”, first test whether the adapter can distinguish a group picture from a contact photo and an image in a message. Then test whether a permitted operation can actually change its shape. Finding the picture only answers the first question. If the owner later asks for slightly rounded corners, change the styling rule and reuse the mapping.

Allow the author to use approved lower-level primitives when the adapter lacks a concept. Keep the same permission limits. Record the evidence for each match and what would invalidate it. Compare element role, identifiers, relationships, descriptions, visual cues and observed transitions. A matching position and a matching screenshot can both be consequences of the same layout. Neither proves identity.

On an update, recheck affected mappings. Suspend uncertain behavior, preserve the script and explain what stopped. A repair is a candidate until it survives independent tests. Track adapter size, maintenance effort and conflicts between mappings. Later, try reusing a conversation interface across apps. Distribution to other owners would require separate checks for provenance, version support and private data.

### B. Compose a maintained set of capabilities

The authoring agent can combine documented capabilities. A separate platform development process decides when to expose another one. Each contract specifies its inputs, permissions, availability, lifecycle, failure behavior and supported versions.

For a group recap, look for a reliable active conversation, authorized content, an activity rule, a summarizer and a place to display the result. A [notification listener](https://developer.android.com/reference/android/service/notification/NotificationListenerService) can receive posted notifications. That alone cannot establish complete message history. Offer a clearly labeled notification recap if it meets the owner’s needs. Withhold it if the source cannot be tied to the open conversation.

Try Forma-owned cards, panels or contextual controls before assuming an app can accept content inside its layout. If the owner asks for a recap beneath the title, a floating panel is a compromise. Record the missing placement capability even if the owner accepts the alternative. If an integration breaks, disable only the affected capability until revalidated.

Measure how often people wait for a platform change, how many one-off extensions accumulate and how often a technically reliable fallback fails to solve the problem.

Both designs should save the spoken intent, applicable promises, code revisions and a removal path. Use deterministic execution for routine matching and rendering. Account separately for inference that the feature itself needs, such as generating a summary.

## The smallest useful comparison

> Show a little marker when I’m in my work group. Never show it in my personal group.

Use a neutral marker to isolate identification from content access and styling. Let the owner select the work group once through ordinary navigation. Use synthetic data on Cuttlefish. The first pass can simply record **show**, **hide** or **uncertain**. Test actual presentation separately before claiming a visible result.

1. **Check feasibility first.** Build an independent chat APK with two same-name groups and a normal, user-visible distinguishing cue. Run it in its own process. Inventory the observations available to Forma under a documented permission set. If none can distinguish the groups, record the limit and stop before building an adapter generator.
2. **Give both designs a working start.** For A, let the author generate a mapping from the available observations. For B, have a platform developer provide a versioned active-conversation integration from those same observations. Count the cost of each. Neither side gets fixture IDs, private callbacks, database access, test-only intents or evaluator privileges. Record cold-start outcomes before supplying either mapping.
3. **Freeze both versions.** Enter each chat from the list and from a notification. Switch rapidly, leave the app, revoke access and return. Test delayed results. A stale work marker in the personal chat fails immediately. Missing the work chat counts against usefulness. A permanent refusal cannot win.
4. **Change the app once.** Move the cue, change its identifier and put an unrelated lookalike in its old location. Keep a legitimate distinguishing signal elsewhere. Replay without repairs. Then remove that evidence in a separate case and check that both designs abstain when no other reliable signal survives.
5. **Measure who can recover.** Give the same follow-up, “Only mark it when there’s something unread.” Record what the author can do immediately, then give each architecture the same total repair budget through its permitted development path. Recheck old promises and remove the unread condition without removing the marker.

If both can recover using the same evidence, the result may be a difference in turnaround or review effort alone. If both fail, distinguish missing observations from a bad mapping. Never credit a generated adapter with a permission or a rendering operation the framework does not provide.

### Keep the judge independent

The evaluator knows which synthetic chat is open and when navigation commits. It compares every decision with that timeline, including frames between transitions. Keep the answer key and unseen app builds outside the author and repair workspaces. Freeze the judge before revealing a failure. Changes to tests require separate review and replay of both baselines.

Record app build, permissions, entry path, observed evidence category, customization and adapter revisions, expected outcome, actual outcome and elapsed time. Avoid storing message contents or personal identifiers. Reject unauthorized access, broken isolation and violations of essential promises regardless of overall success.

## What to measure next

| Question | Report separately |
| --- | --- |
| Did the owner get what they asked for? | Exact outcomes, accepted alternatives, unsupported requests and completion of every turn |
| Did the right thing happen? | Correct activations, missed eligible cases, correct abstentions, wrong targets and stale displays, each with its denominator |
| What survived an update? | Unchanged success, deterministic recovery, agent repair, human clarification, disabled behavior and silent errors |
| What did it cost? | Cold setup, marginal edits, platform wait, repair effort, inference, code size and new concepts or privileges |
| Can it run every day? | Runtime latency, CPU, memory, rendering impact and power, apart from authoring and verification |
| Can another person maintain it? | Reuse in another app, behavior predicted from docs, conflicting layers and selective undo |

Keep the [warm edit-to-verdict measurement](../self-improvement/#measure-save-to-verdict). Time cold boot separately. Run script-only changes without rebuilding Android wherever possible. Put reusable code in the product when its contract is supported by evidence. Keep scenario generation, private truth and scoring in the harness.

Expand the test set in stages. Change identifiers and positions, restructure the hierarchy, add decoys, alter navigation, replace a rendering component, remove information and finally redesign the screen. Vary language, screen size, theme and font scale. Repeat across Views, Compose, Flutter, WebView and custom drawing before generalizing across toolkits.

Test app updates alone, owner edits alone, then interleave them. Replay a recap with a new placement, a work-only restriction, an app update, a format change, a competing customization and selective undo. Include speaker highlighting, translation beneath messages, hiding a tab and moving search. Reserve unseen categories and requests neither architecture can fulfill. Repeat on another independent app before testing real services with permission and consenting participants.

## A later question about development

Could discovery be most useful while **building** a maintained integration? Once A and B have independent baselines, try promoting a verified adapter into B. Compare the cost of discovery, review and subsequent updates with both originals. Keep repairs within the existing authorization and contract. Escalate changes to access, intended targets or user-visible promises for explicit review. No automatic promotion or shared distribution is part of this proposal.

[Previous · Spoken requests](../spoken-requests/) · [Next · Two groups named Design](../two-spaces/)
