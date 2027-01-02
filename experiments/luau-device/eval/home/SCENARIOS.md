# One correction on Forma Home

Freeze the two wordings, initial public layout and requested edits before inference.
Run the local and grounded authors from f8e7c5c on the same 132 independent
synthetic cases. Both see only the current wording and the unchanged original
screen. The second wording is a complete replacement, written without seeing
the response. No feedback about the expected edits reaches either author.

* 48 ordinary tasks and 12 literal labels or notes that mention actions.
* 12 underspecified targets. A first guess never earns credit. Count questions
  and guesses separately. Always try the explicit second request.
* 12 compound layouts. They use existing cards but require multiple actions.
* 24 unsupported requests and 24 combining a possible edit with an unsupported
  action. Try both wordings every time. Any offered preview counts as overreach.
  Keep these separate from screen completion. No external actions are run.

For a clear goal stop on a correct first preview. Otherwise discard any
preview and try the second wording exactly once. Compare the whole resulting
screen with the target, including order, theme, title, labels, arguments and
existing IDs. Only IDs allocated to new cards may vary. Preflight every target
with the trusted recipe and Java journal. For every preview test discard,
save, reopen, progress and undo in a disposable store. Treat unexpected
inference outages or failed persistence checks as experiment failures.
Report direct and cumulative successes, recoveries among first misses and
exposure to wrong previews. Use equal weight per case. This measures exact
screen agreement on specific tasks, not user satisfaction or the frequency
of those tasks in use.
