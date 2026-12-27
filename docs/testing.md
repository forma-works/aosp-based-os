---
layout: guide
title: Test a reader across app changes
permalink: /testing/
nav_order: 18
nav_title: Test a reader
---

# Test a reader across app changes

Test identity and freshness separately. A title can belong to two conversations. A newly selected conversation can still display rows from the last one. Private output should stay hidden until the host can establish both facts for this visit.

## Run the offline suite

From the repository root, use Python 3 with assertions enabled. Keep the complete checkout because `locus.py` imports the shared driver in `spaces/capture.py` even in offline mode.

~~~sh
e=experiments/luau-device/readiness
python3 -B "$e/audit.py"
python3 -B "$e/locus.py"
~~~

The saved Courier trace has five switches. All five look stable while stale. In Twins, a changed count still admits two unsafe cases and misses two ready ones. The second command checks four announcements by the first observation and none at refresh. A passing audit can expose a failing strategy.

## Add a regression case

1. Read `readiness/audit.py` and `trace/observations.json`. Inspect Twins trials 2 and 3. Both change from six to nine early. Only trial 3 eventually drops to two.
2. Write down the decision before editing the reader. A five-message threshold must never display a private recap based solely on the early count. Add a ready case with the same count so a reader that always hides cannot pass.
3. Put synthetic navigation and refresh behavior in `Twins.java`. Keep the expected schedule in the evaluator. Do not feed the expected answer or private app fields to `Reader.java`.
4. Update trial counts, phase ordering and expected values together. Check the actual capture loop before adding a trial. Keep old traces with their matching evaluator revision.
5. Collect into a fresh directory using the [capture instructions](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/readiness#verify-or-rerun). Use only disposable test guests. Re-run the audit on the new output before updating a checked-in trace.

## Review a candidate

| Case | Required behavior |
| --- | --- |
| Same title in two accounts | Hide output if the target cannot be distinguished. |
| Correct target, previous rows | Wait for an authorized freshness signal or decline. |
| A → B → A while work is pending | Reject results tied to the first visit to A. |
| Permission revoked or screen locked | Invalidate pending work and remove private output. |
| Valid target with confirmed current rows | Show the expected result and count missed opportunities. |

Report false displays and missed eligible displays separately. Distinguish replay on a saved trace from fresh capture. Recollect when the app or the observation mechanism changes. An offline pass cannot establish permission to read an independent app. See [research and limitations](../research/).
