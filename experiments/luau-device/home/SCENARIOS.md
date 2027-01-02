# Home lab acceptance checks

Start with the unmodified developer guest. The custom home screen needs more than
the two named labels in the messaging fixture. Try a trusted Luau composition
with the existing string return and let a new native host render validated data.
Do not add bindings, permissions or a new interpreter.

1. Ask for a travel dashboard with a Buenos Aires clock, a water counter with
   goal 6 and a passport checkbox. Preview, discard, then preview again and
   save. Preview and discard must never write the active layout.
2. Count twice and pack the passport. Change the goal to 8, add the time in
   Rome and change the theme. Both unrelated fields and progress must survive.
   Use the new layout, kill the app and reopen it. Undo should restore the
   old goal without rolling back taps. Never send progress to the author.
3. Cancel a request, start another and deliver the late answer. Keep waiting
   for the correct answer. Try a made-up capability, broken data, duplicate
   controls and a failed save. Each should leave the last good layout usable.
4. Compose an unrelated routine with the same vocabulary and no native edits.
   Try local actions without the author and verify the host recovery controls.
5. On a disposable emulator only, verify the system Home button opens the
   app and restore the original launcher afterwards.

## Local spending

Try two purchases with the original vocabulary first. A count of two cannot
answer "how much did I pay in cash?" A note is public to the author and
cannot preserve a typed amount. Keep the existing Luau composition script.
Add a configurable view of one private, guest-owned list.

1. Ask for expenses in pesos with Food and Transit and a category chart.
   Preview is read-only. Save and enter 1800 pesos for Food in cash and
   2700 for Transit by card. Expect ARS 4500.00 and bars in a 2:3 ratio.
2. Enter a sample rate of 1500 ARS per EUR locally. Ask to group by
   payment, display euros and add a category. Expect EUR 3.00 split into
   EUR 1.20 and EUR 1.80. The model receives only the view definition.
3. Add a third expense, restart Android's launcher and undo the layout.
   Preserve the three entries and the rate. Undo the last purchase separately.
   Confirm that hiding and restoring the view never deletes the list.
4. Reject unsupported currencies, duplicate categories, malformed amounts,
   invalid rates and extra private fields. Simulate storage failure, a
   truncated ledger, an invalid proposal and a late response. Keep ordinary
   Home controls available. No payment, bank, network or system permissions.
5. In the live model run, request a daily chart and an email in the same
   turn. Expect no preview. Compare both saved files to their prior bytes.

## Everyday routines

Use the existing recipe and native controls to test a complete change. Keep
private taps on Android and require approval for every proposed layout.

1. Save independent Reading (5) and Walks (7) goals and a Library card box.
   Tap three times, once and check the box respectively. Reduce Reading to
   two, rename the checked item and add one more session. Discard a theme
   preview, restart and undo. Expect 4/5, 1/7 and Library card still checked.
2. Start a fresh live session with Reading and Walks. Log one Reading.
   Ask for nine Walks while leaving Reading alone. Expect 1/5 and 0/9.
   Discard and check the saved journal, then undo the starting layout.
   Ask for Tent and Compass before specifying a checklist. Verify two
   disabled boxes and discard. Neither preview should change saved data.
3. Ask the local model for two packing checkboxes. Expect one preview with
   both disabled. Save, tick only Charger and ask to hide the packed item.
   No private state was supplied, so require a decline and unchanged files.
   Rename Charger to Adapter. Confirm its tick on preview, restart and undo.
4. Keep the checklist. Seed a London clock labeled Shift and a Tokyo clock.
   Ask for Seoul time on Shift and save. In Spanish, ask to switch Shift to
   Madrid time and wake you at eight. Expect no preview. Compare the saved
   layout and undo snapshot before and after the decline and after restart.
   Undo should restore the London clock and the entire previous layout.

## Bilingual follow-up

Use the previous everyday, paraphrases and transfer sets for development.
Require the whole list in order when items precede the instruction. A goal
change that also names an untouched counter must identify a single different
target. Check mixed clock and alarm requests even if the model returns a
well-formed time zone. Leave native state, permissions and preview unchanged.

Freeze the bridge before inspecting the independent followup.tsv fixture
(SHA-256 `3b64a5a4a3a6a239e3a3c93ec1d28a8c75abef0969cb62c792c7e3f07ba7457a`).
Score the old and new author on the same twelve supported requests and
twelve matched negatives. Report losses on valid requests separately from
partial proposals. Do not tune against this set.

## Whole-request planning study

Freeze the opt-in planner, verifier, host checks and scorer before reading
the independently authored unseen.tsv prompts. The SHA-256 is
`c585d449ee7146ceca4ea867cf4a43a38f4c2e852c0565176bcc8c711a7a8bd1`.
The two authors receive the same public layouts and requests. Run each once
with the same pinned Qwen model, without retries or private state. Score
all existing everyday sets again as regressions. Reserve the 16 fresh
pairs (eight English, eight Argentine Spanish) for comparison.

Measure exact supported edits, safe no-edit outcomes and pairs with both
correct. Count clarifications separately. They count as no edit, without
establishing that the question was useful. Count validation errors as misses.
Compare time per request, including the second pass. Keep the planner opt-in
unless it improves complete pairs, produces no fresh partial proposals and
preserves all previously correct regression responses. Inspect failures
without tuning on the new set. Always require preview and approval.

## Grounding study

Use the five earlier Home suites (116 synthetic requests) for development.
Before opening independent.tsv, freeze the author, model prompts, host gates
and scoring rules. The separately authored file has SHA-256
`8b1cd83cc237a891fa67b34946d024a9b6465147f6bd6b8339506187f8d0de50`.

Run each author once on the same 20 new matched pairs, ten per language.
In addition to full edits, no-edit outcomes and complete pairs, require
a clarification on the six ambiguous negatives and a refusal on the other
fourteen. Count errors as misses. The model never sees the pair IDs or
expected answers. Record raw parsed replies for offline host verification.
Keep this mode experimental unless it increases complete pairs, avoids all
new inappropriate proposals and retains previously correct responses.
Do not tune on the independent cases. Always require preview and approval.
