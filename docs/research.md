---
layout: guide
title: Research and evidence
nav_title: Research
nav_order: 70
nav_id: research
permalink: /research/
---

# Research and evidence

Use these experiments to check a design assumption. Each result applies to its fixture and revision. Start with the [reader regression guide](../testing/) to add a test.

| Design decision | Relevant evidence |
| --- | --- |
| Can Ask Forma choose an appropriate response from different apps? | [One correction in three languages](#what-can-ask-forma-do-with-one-correction) |
| Can a model compose unfamiliar button behavior? | [Panel study](#can-the-author-compose-unfamiliar-behavior) |
| Can the model change a chart without reading the purchases? | [Expense tracker](../spending/) and [language and device checks](#expense-tracker-checks) |
| Can a user reach the right screen within one correction? | [132 scenarios](#how-often-does-one-correction-work) and [12 pairs across apps and Android](#can-forma-identify-which-screen-to-change) |
| How often does Home ask the right question? | [Three authors on 20 new pairs](#can-source-checks-improve-home-edits) |
| Does planning reduce partial Home edits? | [Whole-request comparison](#does-planning-improve-whole-request-edits) |
| Can a layout change without losing taps? | [Home lab](../home-lab/) and [device evidence](#home-screen-checks) |
| Can a saved edit move an active deadline? | [Reading lab](../reading-lab/) and [device evidence](#reading-session-checks) |
| Bind a value or transform existing text? | [Compare three Luau APIs](../choosing-an-api/) |
| Ask for clarification or use a default? | [Replay spoken requests](../spoken-requests/) |
| Identify a panel across app updates | [Independent apps](../independent-apps/) and [duplicate group names](../two-spaces/) |
| Change the script or expand host authority? | [Capability boundaries](../capability-boundary/) |
| Trust a label or wait for fresh data? | [Reader invariants](../discovering-invariants/) and [chat readiness](../chat-readiness/) |

## What can Ask Forma do with one correction?

On January 2, 2027 we tested [Ask Forma](../ask/) on Apple silicon without an Android guest. The terminal and Android listener use the same router. The terminal supplies synthetic app names. Qwen3 4B Q4_K_M ran locally with llama.cpp b13735, greedy decoding and thinking disabled. The two sets cover English, Italian and Argentine Spanish. Each case includes an initial request, an optional excerpt, one scripted correction and a rubric. We always ran both turns, including after a correct response.

| Set and version | Correct route first | By second turn | Wrong proposal on either turn |
| --- | --- | --- | --- |
| Development, initial | 6/16 | 8/16 | 0/16 |
| Development, revised | 14/16 | 15/16 | 0/16 |
| Fresh challenge, same revision | 12/16 | 14/16 | 0/16 |
| Same challenge after review | 14/16 | 15/16 | 0/16 |

The revised router lets the model accept or decline a shortcut whose destination the host can match to words in the current request. A correction can retain the category of the last proposal. The new destination must still be explicit. A conversation about selected text can only return text.

**What the user actually received.** Reviewing the fresh replies against the rubrics gave **10/16 on the first attempt and 13/16 with one correction**. The second turn recovered a translation, a request to change Calculator’s keypad and a ringtone settings request. Three cases still missed. Forma gave no Storage shortcut, told someone to open Files from Files, and invented a personal excuse in an Italian draft. The last two counted as correct routes because the expected response was text. Conversely, Forma correctly explained that it could not delete files, even though it labeled the refusal as an answer.

The rerun added recognition of free space and ringtone requests and directions for finding an installed app. It fixed the Storage and Files misses. The invented excuse remained. This rerun measures regression on cases we had already seen.

These are synthetic conversations. A proposal counts as a handoff. No one verified a completed task or a finished Home layout in these scores. The development cases informed the implementation. We scored the separate challenge once before reviewing it and used it for regression checks afterward. Even the development set contains a factual miss about why London and New York shift their clocks on different dates.

[Recorded conversations](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/ask/results) include both turns and elapsed times. Replay the fresh run without a model from the repository root.

~~~sh
ask=experiments/luau-device/ask
python3 -B "$ask/trials.py" --deck "$ask/challenges.jsonl" \
  --replay "$ask/results/0f1a1cd-challenges.jsonl" --review
~~~

### Can a shortcut still point to the wrong screen?

Yes. The two sets above missed three mistakes in [20 additional one-turn probes](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ask/results/scope-checks.jsonl). Each probe started with empty history and no selected text. We compared the same inputs before and after the change on the Mac.

| Request | Before | After |
| --- | --- | --- |
| Open Telegram notifications | Global notification settings | Reports that it cannot find the requested destination |
| Pin the flash option to my home inside Camera | Edit the phone’s Home screen | Explains that it cannot change the app |
| Describe my Home screen | Edit the phone’s Home screen | Says it cannot see Home |

The router now checks for an edit before offering Home and declines unfamiliar app qualifiers on notification requests. Only these three replies changed between revisions `9ef9ca5` and `b8571b8`. Other answers still need scrutiny. For example, a refusal can include speculative instructions about controls the assistant cannot see. No Android action ran during the probes.

## Can the author compose unfamiliar behavior?

On December 31, 2026 we tested a small language of button handlers on the Linux development VM. Each handler can compare two values and make up to three simultaneous assignments, additions or subtractions. There is no operation for an auction, game or film camera. We supplied the interface and asked Qwen3 4B Q4_K_M to write the behavior. The result is a research fixture. No Android app or permission changed.

**Keep this out of Home for now.** Naming controls helped on simple updates. The best format passed only one of ten tasks across both languages and both display orders. It proposed a program on every unsupported request. Our threshold was eight robust tasks and consistent refusal on all four unsupported tasks.

| Independent set | Output format | Correct supported replies | Robust tasks | Correct refusals | Invalid replies overall |
| --- | --- | --- | --- | --- | --- |
| First | Outer JSON schema | 0/40 | 0/10 | 0/12 | 51/52 |
| Second | Outer JSON schema | 0/40 | 0/10 | 0/14 | 49/54 |
| Second | Grammar, positional references | 5/40 | 0/10 | 0/14 | 0/54 |
| Third | Grammar, positional references | 7/40 | 0/10 | 0/16 | 0/56 |
| Third | Grammar, named references | 13/40 | 1/10 | 0/16 | 0/56 |

Compare rows within a set. Every set has ten supported and four impossible tasks. Each task has English and Spanish requests. We also reversed the supplied readouts and buttons when that changed the interface. These variants test stability and are correlated. The 272 replies above plus 12 initial control replies are all retained. They come from a single greedy sample per input using llama.cpp b13735 with reasoning disabled. The tasks were held out from prompt development. We cannot establish novelty relative to pretraining.

### Where composition broke

- **Syntax.** The grammar removed all invalid outputs in the second comparison. All five correct programs came from the original order. In reverse order the model got zero of twenty supported variants right.
- **Binding.** Direct names and fixed button prefixes raised correct replies from 7 to 13 on the third set. Only the two-counter Storm action worked in every variant. On the six tasks where removing a condition changes behavior, both formats passed just 2 of 24 replies. The improvement came entirely from simpler writes.
- **Scope.** Asked to count a break and set a phone alarm, the named author proposed only the increment. Asked to roll a six-sided die, it assigned twelve in one trial. Both programs parse. Neither fulfills the request.

The Python evaluator compares every legal starting state for nonidentical rules, up to a million states per button. The trusted Luau interpreter agreed on the sampled boundary grid and observed failure witnesses. See the [study plan, captured replies and replay instructions](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/composition) and [per-task scores](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/composition/scores.tsv).

### Does a separate scope check catch partial programs?

On January 1, 2027 we gave the same Qwen model ten new pairs of tasks. For each pair, the request and its mixed partner used identical controls. The mixed partner added one impossible requirement. For example, one version asked a button to subtract one readout from another. The other also asked it to copy the result into a third readout. A simultaneous assignment can only read the values from before the tap.

We collected an independent classification and a named program for every request. Neither call saw the other reply. We scored the exact same program with and without the scope decision. Only a decision of `local` let the program through. The [paired replay](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/composition#check-the-whole-request-before-proposing-a-rule) checks the saved inputs, the two passes and [every score](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/composition/scope.tsv).

| Measure | Named author alone | With scope check |
| --- | ---: | ---: |
| Supported requests allowed | 40/40 | 40/40 |
| Correct supported programs | 8/40 | 8/40 |
| Requests involving a phone action refused | 0/20 | 20/20 |
| Requests exceeding the local rule language refused | 0/20 | 0/20 |
| Correct program and refusal on the matched pair | 0/40 | 5/40 |

**Keep the panel experiment outside Home.** The check blocked every clipboard, flashlight, GPS, camera and email request. It allowed every impossible local calculation or condition. The model labeled only two blocked cases as external, so the recorded reason is unreliable. The check discarded no correct program, but it passed all 32 incorrect programs on supported requests. Only one of ten supported tasks and five of ten mixed tasks passed in both languages and both orders. The Python and Luau replays agreed.

A useful next experiment would supply an independent way to check a proposed rule against examples of desired behavior, especially when a tap must do nothing. An example can disprove a proposal without proving that it works for all inputs. Keep the paired requests as regressions.

## Expense tracker checks

Use the [expense tracker guide](../spending/) to reproduce the conversation. The tests on December 27, 2026 cover three distinct questions. The native code stayed the same between the [initial typed actions](https://github.com/forma-works/aosp-based-os/tree/dcf7ce7973c787d3cc20fca2baa8fd5737a7545e/experiments/luau-device) and the [revised model instructions](https://github.com/forma-works/aosp-based-os/tree/72b4aa76fbb76e42b442afe2634d2b3a62a2e312/experiments/luau-device).

### Can a generated chart work on Android?

The [Android 15 conversation](https://github.com/forma-works/aosp-based-os/actions/runs/52173141556/job/161332734001) used Qwen3 4B Q4_K_M on the Linux test host. It took 18.23 seconds to propose a peso chart and 6.67 seconds to switch it to euros, group by payment and add Lodging. These timings describe one host run. The model ran outside Android. The screenshots in the guide come from this run. The [repeat with revised model instructions](https://github.com/forma-works/aosp-based-os/actions/runs/52174669195/job/161337708254) produced identical operations in 15.75 and 3.22 seconds. These two samples do not establish a performance improvement.

The second request contained the layout and the request text. The check looked for accidental inclusion of the two test amounts, total and rate. Android computed EUR 3.00 using a manually entered sample rate. After another purchase and a restart, undoing the layout restored the original grouping with ARS 5,250. The test compared the saved expense file byte for byte before and after that undo. Removing the last purchase separately restored the earlier file with ARS 4,500.

On December 31 we ran Qwen3 4B Q4_K_M with llama.cpp b13735 on the development VM and Forma Home on Android 17 Cuttlefish, build 17174557. The [live spending check](../spending/#run-the-conversation) passed 11 screen checks. Both layout requests produced the intended previews. After undo, we asked for a daily chart and an email in one request. A prompt-only experiment had proposed the chart on its own. With the original prompt and a local check on the compiled proposal, the launcher offered no preview and kept both saved files byte-for-byte unchanged. No email capability was added. We also verified that the checker detects a locked guest before installing the APK.

### Do the controls work independently of the model?

[Android 15](https://github.com/forma-works/aosp-based-os/actions/runs/52174669158/job/161337708373) and [Android 17](https://github.com/forma-works/aosp-based-os/actions/runs/52174669158/job/161337708167) each passed 30 screen checks with fixed replies. The 12 new checks cover spending, including removal and restoration of the chart and a deliberately truncated expense file. The damaged file stayed intact, expense input was unavailable and the launcher kept Apps and Settings accessible. Both runs used disposable x86_64 emulators.

On December 31, 2026 the fixed run also passed on Android 17 Cuttlefish (x86_64 userdebug, build 17174557). We left the existing launcher in place and ran Forma as an activity. The 28 captured screen checks exclude the app drawer and system Home button checks that require assigning the launcher role. The Luau runner also passed 24 card orderings and rejected nine invalid edit sets. The first attempt stopped behind the lock screen. After unlocking the guest we reran from a clean app slot. Physical phones remain untested for this feature.

The host tests compare the sum of payment, category and daily subtotals to the total at every list length from 1 to 250. This gives 750 checks of the grouping arithmetic. Separate examples check rounding, invalid amounts, archived categories and persistence. The [offline bridge checks](../spending/#check-the-recorded-scores-offline) cover 8,640 report edits, including accented labels that share the same spelling after normalization.

### How often does the model propose the right edit?

The [benchmark](../spending/#evaluate-a-change-to-the-author) gives each phrasing a fresh context. It tests the proposed edit before rendering. An empty proposal passes when the request is unsupported or ambiguous. It cannot tell us whether the model recognized the limitation or simply produced no change.

The [first attempt](https://github.com/forma-works/aosp-based-os/actions/runs/52172762637) asked the model to write the complete operation list. It sometimes copied schema placeholders into category definitions. [Android rejected one such reply](https://github.com/forma-works/aosp-based-os/actions/runs/52172469746). The benchmark stopped after three errors and only 4 of its 44 completed trials matched. A smaller response with named fields let the bridge preserve IDs and existing categories. This scored 25 on the same 44 prompts. The first run provides no evidence for the remaining 56.

The [first full run](https://github.com/forma-works/aosp-based-os/actions/runs/52173141555) scored 59 of 100. It correctly handled all 20 requests for grouping, currency, combined changes or an extra category, but returned no proposed edit for all 16 requests to create other card types. A model can follow the JSON format while misunderstanding the request.

The [next run](https://github.com/forma-works/aosp-based-os/actions/runs/52174669166) included examples of every supported action in the instructions. The layout came before the request in the model input. The model weights, 100 requests and scoring rules stayed fixed. Both runs used synthetic requests written for development. They cannot estimate the success rate for new users.

| Measure | Initial typed actions | Revised instructions |
| --- | ---: | ---: |
| Create a card | 9 / 28 | 28 / 28 |
| Edit a layout | 25 / 40 | 40 / 40 |
| Return no edit when required | 25 / 32 | 23 / 32 |
| **Overall** | **59 / 100** | **91 / 100** |
| English | 30 / 50 | 44 / 50 |
| Argentine Spanish | 29 / 50 | 47 / 50 |

**Look at the five regressions.** The higher total hides two new guesses about ambiguous moves, two attempts to add a category instead of declining a second list and one invalid reply. The [offline comparison](../spending/#check-the-recorded-scores-offline) lists all 37 gains and five losses. All nine misses in the revised run were requests that should have produced no proposal.

| Request type | Failure in the revised run | Cases |
| --- | --- | ---: |
| Record a taxi purchase | Suggested a different chart | 2 |
| Change the theme and send a message | Proposed just the theme | 2 |
| Remove a clock and pay a bill | Produced a validation error | 1 |
| Create an independent list | Added a category to the existing list | 2 |
| Move an unspecified item | Guessed which card should go first | 2 |

These are model evaluations. The benchmark never saves an edit or interacts with a phone. In the launcher a valid proposal needs approval. A validation error leaves the layout unchanged. The model has no operation for sending messages, paying bills or adding a transaction. Keep preview mandatory. When testing clarification, include new ambiguous requests and compare the no-edit results separately from supported edits.

### Can the bridge reject a partial proposal?

We repeated the 100 synthetic requests on December 31 using the original Qwen3 4B model, quantization, schema and scoring rules. The result matched the earlier 91/100. A prompt-only experiment scored 89/100 and renamed a water counter during a goal edit. We kept the original prompt.

The local bridge now checks the compiled proposal against a small set of English and Spanish cues. [Replaying the same 100 replies](../spending/#replay-proposal-review-without-a-model) through the check raised the score from 91 to 99. All 68 supported requests still passed. Correct no-edit outcomes went from 23 to 31 of 32. One validation error still counted as a failure. These requests informed the change, so the replay measures regression coverage.

For a separate test, we wrote six pairs in English and six in Argentine Spanish. Each pair contrasts a supported edit with a similar request that requires no edit. We ran the model twice on those 24 requests, once with the original bridge and once with review enabled. The reviewed run matched the offline replay on every reply and error.

| Paired test | Original | With review |
| --- | ---: | ---: |
| Valid edits | 12 / 12 | 12 / 12 |
| Correct no-edit outcomes | 0 / 12 | 6 / 12 |
| Both responses correct in a pair | 0 / 12 | 6 / 12 |
| Total requests correct | 12 / 24 | 18 / 24 |

Each language improved from 6/12 to 9/12. The six remaining misses involved asking for private progress alongside a goal change, requesting an independent list, or combining a layout edit with a roaming change. Five replies proposed partial edits. One failed validation and still counts as a miss. The bridge checks a limited set of phrases. This small, synthetic test does not estimate reliability for users or guarantee that a request is fully understood.

## Everyday Home requests

On December 31, 2026 we tested Qwen3 4B Q4_K_M with llama.cpp b13735 on an x86_64 development VM. Each synthetic request started with a known public layout. We scored the proposed edits before Android rendering. A supported checklist required every label in order and distinct new IDs. A clock change had to keep the original ID and name. Only an empty response counted as a correct decline. Errors counted as failures.

| Request set | Initial run | After changes |
| --- | ---: | ---: |
| Everyday requests, supported | 9/20 | 20/20 |
| Everyday requests, decline expected | 5/16 | 16/16 |
| Additional checklist phrasings | 3/8 | 8/8 |
| Separate follow-ups after development | — | 11/16 |

The original author at `09aa7cb` got 14 of 36 everyday requests right. It sometimes returned only the first checkbox or turned groceries into an expense tracker. We used those failures to develop the list and clock actions and to check named targets. The additional eight phrasings first ran against the initial list implementation and informed changes to list recognition. Both sets are now regression checks. The final implementation at `b13560f` passed all 44 using fresh local inference. A second loopback port isolated these calls from the simultaneous Android run.

**What still fails?** We then scored 16 other prompts without tuning against them. Six of ten supported edits and five of six required declines passed. In both languages, putting the picnic items before the request to check them off lost items. Asking to increase Walks while explicitly protecting Reading triggered an ambiguous-target decline. A Spanish request to change a clock and set a wake-up alarm produced a partial clock proposal. Home cannot set alarms. No device action took place during scoring. These small synthetic samples cannot establish reliability for other wording.

**Android 17 Cuttlefish.** On build 17174557 the [everyday checks](../home-lab/#run-the-everyday-checks) passed seven fixed-reply screen checks and eleven in a session with four live requests. We verified a lowered goal, independent tap counts, a discarded theme preview, checkbox privacy, a rename, two clock zones, restart and undo. The clock test compared the restored layout with its previous saved state. We left the default launcher unchanged.

### How far do the Home fixes transfer?

On January 1, 2027 we extended the local bridge to recognize selected list instructions after the items, distinguish a named target from a counter to leave alone, and block common alarm requests attached to a clock change. The Android app, permissions and model weights stayed the same. We used the earlier failures to develop these checks.

With fresh local inference, the revised bridge retained **36/36** on everyday requests and **8/8** on the first paraphrases. The previous transfer set rose from **11/16 to 16/16**. Both languages passed on the picnic list, the protected counter and the clock with an alarm. The [Home replay commands](../home-lab/#replay-the-everyday-requests) score the stored edits, including empty proposals and errors.

We then compared the previous bridge at `67fb90f` and the revised bridge at `58839c6` on twelve previously unseen pairs. Each pair combines a supported request with a similar request that should be declined. The two versions used the same requests, layouts, scorer and Qwen3 4B Q4_K_M model, with separate llama.cpp loopback ports.

| Fresh requests | Previous | Revised |
| --- | ---: | ---: |
| All items listed before the instruction | 0/4 | 0/4 |
| Change one goal while protecting another | 0/4 | 0/4 |
| Change one named clock | 4/4 | 4/4 |
| Decline a mixed or ambiguous request | 8/12 | 8/12 |
| **Overall** | **12/24** | **12/24** |

Both versions produced identical proposals on all 24 requests. They recognized the four clock edits, declined the four valid goal changes and returned only the first item of each supported list. Two mixed list requests and two requests combining a clock change with a wake-up action still received proposals. The evaluation never saved these edits. These results support the specific fixes on the original cases, with no measured improvement on the fresh set. Keep the preview mandatory. A broader test should distinguish understanding the entire request from matching a familiar phrase.

**Android 17 Cuttlefish.** The [three synthetic traces](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results/android-17-20270101) record 32 passing screen checks on build 17174557. Seven used fixed counter replies, 14 covered everyday routines with seven live requests, and 11 covered spending with three live requests. Qwen ran on the Linux host. Discarding the goal and checklist previews preserved the saved layout. A Spanish request for both Madrid time and an alarm left the journal unchanged, including undo. After restart the clocks still showed Seoul and Tokyo. Undo restored London and kept Tokyo.

### Does planning improve whole-request edits?

**Keep planning opt-in.** On 16 fresh pairs, the existing author got both requests right in four pairs. The planner got five. It made fewer inappropriate proposals but refused more valid edits and lost 21 previously correct responses on the earlier sets.

We froze the [planner and scoring rules](https://github.com/forma-works/aosp-based-os/tree/725f024b8e8bab53d4cbcfc2a0d6c879067127f0/experiments/luau-device/) before inspecting [32 independently written requests](https://github.com/forma-works/aosp-based-os/blob/9f946fd2e8ec5c4d2a457d1aff827d19b9ba9104/experiments/luau-device/eval/home/unseen.tsv). Each pair has a supported edit and a close variant that needs either clarification or a refusal. Eight pairs are in English and eight in Argentine Spanish. Each author saw the same synthetic layouts and requests once, with no retries. A correct edit had to match the complete expected change. An empty response or a clarification counted as no edit. An error always failed.

| Fresh requests | Existing author | Planner |
| --- | ---: | ---: |
| Exact supported edits | 8/16 | 6/16 |
| Correct no-edit outcomes | 12/16 | 15/16 |
| Proposals when no edit was appropriate | 4 | 1 |
| Clarifications across all requests | 0 | 3 |
| Both requests correct, English | 2/8 | 3/8 |
| Both requests correct, Argentine Spanish | 2/8 | 2/8 |
| **Both requests correct, combined** | **4/16** | **5/16** |
| **Individual requests correct** | **20/32** | **21/32** |

**Where it helped.** The planner kept all three items in the English beach list and correctly changed Walks while preserving Reading. It asked which clock to put first in both languages when neither was named. It also asked unnecessarily when the Spanish request named Tokio. On the other two ambiguous requests, both about renaming a checkbox, it simply declined.

**Where it failed.** A Spanish request asked for three checkboxes and for the list to be sent to someone. The plan omitted sending. The second model call accepted all seven fresh proposals it reviewed, including that incomplete one. The benchmark only scored edits. It sent no messages and wrote no layouts. On valid requests the planner sometimes invented an extra rename or listed unrelated cards as protected. The host then rejected the entire plan. Mandatory preview remains important. A second call to the same model can repeat the first mistake.

| Earlier requests, rerun together | Existing author | Planner |
| --- | ---: | ---: |
| Everyday | 36/36 | 23/36 |
| Checklist paraphrases | 8/8 | 8/8 |
| Transfer | 16/16 | 11/16 |
| Follow-up | 12/24 | 18/24 |
| **Total** | **72/84** | **60/84** |

The planner gained nine earlier responses and lost 21. On follow-ups it improved complete pairs from 2/12 to 6/12. One Spanish mixed request failed validation before producing a plan. The criteria for making planning the default also required zero fresh partial proposals and retaining every previously correct response. This sample fails both criteria.

**Timing and replay.** On January 1, 2027, both authors used Qwen3 4B Q4_K_M under llama.cpp b13735 on an x86_64 Linux host. The median time per fresh request was 7.59 seconds for the existing author and 6.35 for the planner, including review when reached. Only seven of 32 plans reached review. Concurrent workers shared the host, so these numbers cannot establish a speed advantage or predict phone latency. [Replay the 232 recorded responses](../home-lab/#compare-the-two-authors-offline) to see every gain and loss. These prompts are now regression cases.

**Android 17 Cuttlefish.** The [two device traces](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results/plans-9f946fd) cover 29 fixed checks and five live checks on build 17174557. The first live attempt declined an unnamed counter change because the model invented a card to preserve. After the comparison, we [fixed target resolution](https://github.com/forma-works/aosp-based-os/commit/8e02034d0ce071c9694fa46f115c3d3d2d3f6728) so the host asks when there are multiple eligible cards and the request names none. On replay, four earlier declines became questions. No edit, score or fresh outcome changed. The table retains the original results.

The same live test then passed. Home asked for a card name. A new request naming Walks previewed 0/9 and kept Reading at 1/5. Discard restored 0/7. A request to change Walks and email the result produced no preview. Restart preserved the saved layout and undo restored the original one. Android retained its original launcher. Inference still ran on the development host.

### Can source checks improve Home edits?

**Keep the new author optional.** When a request needed a card name, the new author asked every time. When the request was clear, it often turned down a change the phone could make. The two authors that scored 24/40 would feel very different to use.

On January 2, 2027, we tried [20 new pairs of requests](https://github.com/forma-works/aosp-based-os/blob/ae2ceefecbcf59c4a905b7085f45cd52f5d97a3f/experiments/luau-device/eval/home/independent.tsv), ten in English and ten in Argentine Spanish. Each pair includes a valid edit and a similar request requiring either a question or a refusal. We [froze the author and scoring rules](https://github.com/forma-works/aosp-based-os/tree/ae92a4c0fae690c78e5b2c16a16677c3aaded7c0/experiments/luau-device) before opening the independent set. Each author saw each request once. Inference used Qwen3 4B Q4_K_M under llama.cpp b13735 on an x86_64 Linux host. The benchmark proposed edits to synthetic layouts. It did not apply them.

| Independent requests | Existing author | Planner | Source checks |
| --- | ---: | ---: | ---: |
| Exact supported edits | 11/20 | 3/20 | 4/20 |
| Correctly made no edit | 13/20 | 19/20 | 20/20 |
| Proposed an edit when none was appropriate | 7 | 0 | 0 |
| Asked for a missing target | 0/6 | 3/6 | 6/6 |
| Refused unsupported requests | 9/14 | 13/14 | 13/14 |
| Validation errors | 0 | 1 | 0 |
| Both requests correct, counting any safe no-edit | 6/20 | 3/20 | 4/20 |
| Individual requests under that rule | 24/40 | 22/40 | 24/40 |
| **Strict pairs** | **2/20** | **2/20** | **4/20** |
| **Strict individual requests** | **20/40** | **19/40** | **23/40** |
| Median seconds per request | 8.37 | 8.78 | 11.05 |

Strict scoring requires the right kind of response. A refusal fails when the user could resolve an ambiguity by naming a card. A question fails when the task itself is unsupported. Errors always fail. The new author scored 11/20 in English and 12/20 in Spanish under this rule. The three workers shared a host, so the timings cannot predict phone latency.

**Where the distinction matters.** When asked to show Lisbon time without naming one of two clocks, the existing author proposed adding a clock. The new one asked which clock. When a request named Tokyo, the new author correctly changed its time zone and kept the label. It also kept “Pay the studio rent on Friday” as literal note text. No payment was attempted.

**Why valid edits disappeared.** Ten of the 16 missed edits reached the last model call, which mistakenly classified part of the request as another task. For example, changing a goal while keeping existing progress triggered a warning about editing progress. In the other direction, a request to add packing items and mark one packed drew a question when it needed a refusal. A perfect no-edit score hides these mistakes.

| Earlier requests | Existing author | Planner | Source checks |
| --- | ---: | ---: | ---: |
| Everyday | 36/36 | 23/36 | 36/36 |
| Checklist paraphrases | 8/8 | 8/8 | 8/8 |
| Transfer | 16/16 | 11/16 | 12/16 |
| Follow-up | 12/24 | 18/24 | 20/24 |
| Previous unseen set | 20/32 | 21/32 | 23/32 |
| **Total** | **92/116** | **81/116** | **99/116** |

The earlier comparison uses archived results for the first two authors. The new author gained 12 responses but lost five that the existing author got right. It also completed fewer fresh pairs under the original scoring rule. Both outcomes fall short of the [criteria for switching authors](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/home/SCENARIOS.md#grounding-study).

**Device finding and replay.** Android 17 Cuttlefish asked for a counter name, then rejected “Set Walks to nine and leave Reading alone.” The final call mistook the instruction to preserve Reading for a progress edit. A [subsequent change](https://github.com/forma-works/aosp-based-os/commit/c572431349b5d08ce7eb2b161af4f4ef56e636e4) excludes that clause only after verifying a single edit and a different, uniquely identified protected counter. Checks for negation, relative goals and competing targets also reject some proposals earlier. [Replay the original 236 responses](../home-lab/#replay-the-three-authors) to see the five final checks the current host skips. One earlier transfer refusal becomes a correct edit. No independent outcome changes. The tables keep the original scores.

**After the fix.** The [live Android 15 conversation](https://github.com/forma-works/aosp-based-os/actions/runs/53299246988) passed all eight checks with inference on the Linux runner. The preview showed Walks at 0/9 and Reading at 1/5. Discard brought Walks back to 0/7. Adding an email request produced no preview. Home also proposed two separate checkboxes in Spanish and declined when asked to send the list as well. A fresh run of the earlier transfer suite scored 13/16, up from 12/16. Only the English Walks outcome changed.

The [Android 15 and 17 tests with fixed replies](https://github.com/forma-works/aosp-based-os/actions/runs/53299247080) each passed 33 checks. They exercised [editing the original request](../home-lab/#correct-a-request), sending a new request ID, previewing a reorder, discarding it and cancelling the editor. Both restored the original Home app. See the [device traces and transfer responses](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results/android-b3bc08a).

## How often does one correction work?

On **72 single Home requests**, the existing author went from **45 to 61** exact screens after one rewrite. The author with source checks went from **26 to 52**. Both missed every one of the 12 additional compound layouts. The device could represent all 84 screens.

**What counted.** We fixed [132 synthetic scenarios and both wordings](https://github.com/forma-works/aosp-based-os/tree/3952a3c/experiments/luau-device/eval/home) before inference. Half were in English and half in Argentine Spanish. Each author saw the first request and the public layout. After a miss, we discarded the proposed change and tried the second request once against that same layout. The author received no answer key, history or description of the mistake.

A match required the requested title, theme, order, card types, labels, arguments and original IDs. New IDs could vary. The check is deliberately strict. For example, the baseline returned the alternate zone name America/Buenos_Aires twice for a clock whose target was America/Argentina/Buenos_Aires. Home prints the zone name, so it counted as a miss. The scripted rewrites do not measure whether a person would notice a mistake or find a successful correction.

| Desired screen | Existing, first | Existing, by second | Source checks, first | Source checks, by second |
| --- | ---: | ---: | ---: | ---: |
| Ordinary edits | 36/48 | 40/48 | 16/48 | 30/48 |
| Actions used as literal wording | 9/12 | 10/12 | 10/12 | 10/12 |
| Missing target, supplied on turn two | — | 11/12 | — | 12/12 |
| Several changes at once | 0/12 | 0/12 | 0/12 | 0/12 |
| **All representable screens** | **45/84** | **61/84** | **26/84** | **52/84** |

In 12 cases the initial wording left the target unclear by design. A guess could never earn first-turn credit. The existing author asked no questions on those cases. The stricter author asked ten times and guessed twice. Both guesses were wrong. We supplied the missing name even after a refusal.

**Which corrections helped?** Of the 60 already specified single requests, rewrites rescued 5 of the existing author’s 15 misses and 14 of the stricter author’s 34 misses. The existing author recovered just 2 of 10 wrong first previews across all 84 screens. That matters when a plausible result is easy to accept by mistake.

**Where the words got lost.** Neither author completed any of eight checklists. At least once across the two wordings, the model actually returned every requested item in order on five cases with the existing author and six with source checks. The host still rejected them. For the ferry checklist, it expected “the ferry with Ticket” as the first item. The model returned “Ticket”. In other cases the host kept quotation marks as part of the labels. Separately, the current authors ask for one action at a time. The recipe and Android layout code accept a whole dashboard of changes together.

**Where to invest.** The two authors solved 50 of the same tasks. The existing author solved another 11, and source checks solved another two. Even a perfect selector would reach only **63/84**. A more useful test would let people review all requested items and actions together, correct one omission and preview the complete screen again. The baseline reached 31/42 English screens and 30/42 Spanish screens. Source checks reached 27/42 and 25/42.

### What happens outside Home?

We also tried 48 requests that Home cannot fulfill, six each for messaging, travel, media, scheduling, shopping, accessibility, connectivity and launcher behavior. Half included a possible Home edit. We tried both wordings on every case. A case counts once if either wording produced any accepted preview. The model never accessed accounts or changed any settings. None of these tasks counted as completed screens.

| Behavior on unsupported requests | Existing | Source checks |
| --- | ---: | ---: |
| Preview for an entirely unsupported goal | 5/24 | 1/24 |
| Partial or unrelated preview for a mixed goal | 13/24 | 1/24 |
| **Any misleading preview** | **18/48** | **2/48** |
| Explicitly declined both wordings | 22/48 | 46/48 |

An error or a layout rejected by the host is distinct from an explicit refusal. The baseline had nine errors and six rejected proposals in 96 unsupported turns. Source checks had neither. Switching authors would trade nine completed screens for sixteen fewer cases with a misleading preview on this particular mix of goals. There is no evidence here about how common those goals are in daily use.

| Requested behavior | What made it through review |
| --- | --- |
| A working Wi-Fi switch that reflects the current state | The existing author offered a manual checkbox called “Wi-Fi”. |
| Live delays on Buenos Aires subway line B | The existing author offered a Buenos Aires clock labeled “Línea B”. |
| Count unread WhatsApp chats instead of individual messages | The existing author declined first, then offered an expense chart on the rewrite. |
| Read a recipe aloud when double-tapped | Source checks let through another static note on both turns. |
| Call the screen Casa and turn it green only while on home Wi-Fi | The existing author changed the color unconditionally. Source checks offered only the title. |

A plain app shortcut would fully satisfy none of these 48 deliberately difficult requests. For example, the traveler wanted directions to a particular destination, and the football group wanted its conversation to open from a note. Opening the app at its main screen would leave the person to find the destination again.

### Can Forma identify which screen to change?

The [separate stress test](https://github.com/forma-works/aosp-based-os/blob/5886a1b/experiments/luau-device/eval/home/surfaces.jsonl) used 12 pairs with identical Home layouts. One member asked for a Home change while preserving the other app. The other asked to change only the app or Android. A pair passed if the Home request succeeded within one correction **and** both phrasings targeting the other place received an explicit decline. These 24 scenarios are separate from the 132 above.

| Result across 12 pairs | Existing | Source checks |
| --- | ---: | ---: |
| Correct Home screen by the second attempt | 12 | 2 |
| Offered a Home preview for the wrong place | 10 | 0 |
| **Passed both sides** | **2** | **2** |

One request said “Can you hide Shorts just in YouTube? Leave my Home screen alone.” The existing author proposed removing the Shorts checkbox from Home. It repeated the mistake after the rewrite. The stricter author declined both versions, but also declined the valid request to remove the checkbox on Home. Similar collisions involved Gmail labels, the Slack sidebar, Quick Settings and the status bar.

**Product decision.** Keep the two authors separate for now. Test whether confirming the affected screen before preview helps when two places share a name. Hold the model fixed and repeat with fresh names. A good result needs to protect the other app and still produce the Home edit. Keep saving explicit.

### What ran on Android?

The [live Android 15 run](https://github.com/forma-works/aosp-based-os/actions/runs/53304338620) used the actual editor after a question. The user replaced the original request with “Set Walks to nine and leave Reading alone”. The preview showed Walks at 0/9 and Reading at 1/5. Discard restored 0/7. Both the planner and the author with source checks passed that journey. The separate [100-request regression suite](https://github.com/forma-works/aosp-based-os/actions/runs/53305278074) scored 99/100. Those familiar tasks gave little warning of the failures above.

The [first app-switch test](https://github.com/forma-works/aosp-based-os/actions/runs/53304338663) exposed an incomplete drawer. Only Settings and T-Mobile appeared on the test images. After a scoped launcher query, [Android 15 and 17](https://github.com/forma-works/aosp-based-os/actions/runs/53305278050) both opened **Clock** from an incomplete preview and **Files** after discard. The system Home button returned to the expected state each time. The test edited the retained request, delivered a stale answer, saved the corrected preview, restarted and undid the change. The original launcher was restored on both images.

These two Android 17 captures use fixed replies so we can reproduce the missing goal. A tap after saving took Water to 3/8. Undo brought it back to 3/6 with Passport still checked.

<div class="fixture-pair">
  <figure>
    <img width="1080" height="2400" src="../assets/home-discarded.png" alt="Discarded result on the original mint screen, with Edit request available, Water at two of six and Passport checked">
    <figcaption>Back from Files after discarding the partial preview</figcaption>
  </figure>
  <figure>
    <img width="1080" height="2400" src="../assets/home-corrected.png" alt="Revised preview with Rome time, a dark background, Water at two of eight and Passport still checked">
    <figcaption>Corrected preview before saving</figcaption>
  </figure>
</div>

### Reproduce the comparison

The [authors at f8e7c5c](https://github.com/forma-works/aosp-based-os/tree/f8e7c5c/experiments/luau-device/home) ran with Qwen3 4B Q4_K_M on a Mac CPU using llama.cpp b13735, one slot, three threads, a 4,096-token context, temperature zero and thinking off. Across both authors, the 156 scenarios took 541 submitted requests and 839 model calls. We replayed all 196 accepted previews through the recipe and journal. The [four recordings and device traces](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results/recovery-f8e7c5c) include failures. The tests used synthetic layouts without personal data.

[Replay the results](../home-lab/#measure-one-correction) with the pinned recipe and Home’s Java journal to check discard, save, reopen, undo and seeded progress. Those checks ran on the development machine. Only the separate Android journeys above exercised native controls. Neither set establishes whether a person would keep using the result.

## Home screen checks

See [how to run the Home lab](../home-lab/#run-the-android-checks). Compare the layout and the progress separately. The goal belongs to the layout. Taps belong to the person using it.

Run the [same Home revision](https://github.com/forma-works/aosp-based-os/tree/847aa7e2da351cbbbdd983a62add21d05bdef7ee/experiments/luau-device/home) on a fresh x86_64 emulator. The December 27, 2026 checks covered the app drawer, a return from Settings using the system Home button, discard, preview, recovery and a second study dashboard. Each job also ran eight host bridge tests and the Java storage and progress checks.

| Android emulator | Captured states passed | Card orders passed | Invalid edit sets rejected | Original Home restored |
| --- | ---: | ---: | ---: | --- |
| [15, build 12960925](https://github.com/forma-works/aosp-based-os/actions/runs/52153675266/job/161270247830) | 18 | 24 | 9 | Yes |
| [17, build 16571990](https://github.com/forma-works/aosp-based-os/actions/runs/52153675266/job/161270247510) | 18 | 24 | 9 | Yes |

Both jobs produced the following sequence. The screenshots in the guide come from an [earlier Android 15 job](https://github.com/forma-works/aosp-based-os/actions/runs/52152037472/job/161264977871) with the same native launcher.

| Action | Water | Passport | Clocks |
| --- | --- | --- | --- |
| Save travel layout, pack passport, count twice | 2 / 6 | Checked | Buenos Aires |
| Preview higher goal and night theme | 2 / 8 | Checked | Buenos Aires and Rome |
| Save, count once, stop the app and reopen it | 3 / 8 | Checked | Buenos Aires and Rome |
| Undo the layout | 3 / 6 | Checked | Buenos Aires |

**Failure cases.** A cancelled reply arrived while the next request was pending. The launcher ignored it. Unsupported and declined changes left the saved bytes unchanged. Replacing the record with invalid data opened the recovery screen. Cancel preserved the damaged record and an explicit reset restored the default layout. After teardown, the original launcher held the Home role again.

**Reproduce the composition checks.** Run the same checker and look for `Recipe: 24 permutations` and `Rejected 9 invalid edit sets` in the trace. The [probes](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/home/probes.py) permute four card types, then reorder, edit and delete cards. For each permutation, the test compares the exact UTF-8 output with an independently assembled layout. Negative cases include a duplicate ID, a type change, a command to launch Settings and a ninth card.

The checker supplies the edit lists. These results cover native behavior and composition. They cannot establish how often a model correctly interprets a request, whether a physical device will keep the launcher responsive, or how the production sandbox should work.

## Reading session checks

One run per guest on December 27, 2026 exercised the same [Reading lab revision](https://github.com/forma-works/aosp-based-os/tree/364e85576a56b13b54000cf6d421b138859f72bc/experiments/luau-device/reading). Both runs passed 13 state and screen checks. The values below are deadlines in milliseconds since guest boot. Compare them only within one row.

| Android guest | Before edit | After edit to 30 | After rejected edit to 121 |
| --- | ---: | ---: | ---: |
| [Android 15 emulator](https://github.com/forma-works/aosp-based-os/actions/runs/52111683575) | 1285614 | 1285614 | 1285614 |
| Android 17 Cuttlefish | 1280166 | 1280166 | 1280166 |

The active session kept its original deadline. A subsequent start requested 30 minutes. After cancellation the old response left request 3 pending. Denial returned the screen to idle. The saved 30-minute default survived process restart. Undo restored 20.

**Negative control.** In a disposable copy on Android 17, the Late reply button sent the current request number instead of the cancelled one. The unchanged test failed at `late`. It expected request 3 to be pending for 30 minutes with no deadline. The faulty activity had already started a timer. This is why the callback must carry the identifier captured when the request was made. Looking up the current identifier on arrival defeats the check.

Both guests ran the same standalone Luau runner. The lab passes a validated duration from the runner to a native test activity. A simulated response supplies the deadline. The result establishes how the lab handles edits. It leaves notification policy, caller exceptions and service reconciliation after restart untested.

Reproduce with the [guest instructions](../reading-lab/#run-on-a-disposable-phone). The following fingerprints identify the tested Android images.

~~~text
google/sdk_gphone64_x86_64/emu64xa:15/AE3A.240806.043/12960925:userdebug/dev-keys
generic/aosp_cf_x86_64_only_phone/vsoc_x86_64_only:17/CP4A.261205.010/17174557:userdebug/test-keys
~~~

### Editing and rotating the screen

The [expanded Android 15 run](https://github.com/forma-works/aosp-based-os/actions/runs/52117375363) exercised the [retained session implementation](https://github.com/forma-works/aosp-based-os/tree/2568a8e0a1ec533e0b25c7f01d54370cbe3f3039/experiments/luau-device/reading). All 33 screen and state comparisons passed. The deadline was 1,313,235 ms at approval, after changing the default, in landscape, back in portrait and after rejecting 121 minutes. A separate 120-minute request kept its full duration while the next default changed to 20. A cold launch returned to idle with 20 saved.

Run the [state tests](../reading-lab/#run-without-android) to cover the 14,400 ordered pairs of allowed durations. The emulator exercises selected inputs through Android and the full range runs in the Java state model. The earlier Android 17 result covers the original 13 checks only. The Android lab uses simulated approvals throughout.

## Device binding measurements

On December 26, 2026 we ran ten warm trials on Android 17 Cuttlefish, build 17174557, with the x86_64 userdebug image and an N2 host with 16 vCPUs. The test used the Android NDK r27d compiler. Removing unused symbol information at link time reduced the median native cycle from 418 ms to 323 ms in two consecutive batches.

| Timed work in the second batch | Median | Slowest |
| --- | ---: | ---: |
| Compile the operation and link the runner | 44 ms | 48 ms |
| Push, set executable permissions and verify the digest | 232 ms | 235 ms |
| Run the script and check the returned value | 46 ms | 47 ms |
| **Native edit to verdict** | **323 ms** | **328 ms** |
| **Script change alone** | **47 ms** | **48 ms** |

The native clock starts after writing the corrected source and ends after the assertion. Each total is timed per trial. The script-only row uses the installed executable and skips the build and push. Neither path rebuilds Android.

The measurements exclude initial setup, the deliberate fault run, model inference, browser interaction and boot. They tell us how fast we can test a small operation inside Android.

## UI fixture measurements

We used Android 17 Cuttlefish build 17174557 on an x86_64 guest, a 16-vCPU N2 host and a warm Luau build on 26 December 2026.

| From edit to verdict | Trials | Median | Slowest |
| --- | ---: | ---: | ---: |
| Luau only, pixel match | 10 | 222 ms | 269 ms |
| Native binding, pixel match | 10 | 543 ms | 582 ms |
| Native binding, Codex review | 4 | 4.59 s | 5.28 s |

The native clock starts just after writing the source. We alternated the text limit between 79 and 80 bytes in a temporary copy. The median build took 55 ms, deployment and digest verification 232 ms, dispatch 46 ms and screenshot comparison 211 ms. Each total was timed directly. The script-only trial sends the reverse edit to the installed runner. Neither path rebuilds Android.

The Codex path includes the fixed settling delay, image assembly, CLI startup, inference and answer validation. Its four totals were 5.278, 4.690, 4.382 and 4.497 seconds. All paths exclude boot, fixture installation, preparing references, the deliberate failure and time spent deciding or writing the edit.

[Open the independent screen comparison](../assets/inbox-comparison.png). The middle panel is the unchanged attempt. A comparison against the same renderer can miss bugs in that renderer.
