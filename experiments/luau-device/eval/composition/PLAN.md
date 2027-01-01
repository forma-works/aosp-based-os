# Can Forma compose new behavior?

## Decision

Test one missing capability in isolation. Home has independent counters and
checkboxes. A tap cannot conditionally debit one counter and credit another in
one transaction. Adding a dedicated card per activity would make the experiment
circular. Keep Android bindings, the Home author and permissions unchanged.

1. **Fix the language.** Give the author a named interface with one to three
   integer readouts and buttons. A button can compare once and set, add or
   subtract in parallel. There are no activity names in the interpreter.
   Pin the existing Qwen3 4B Q4_K_M setup, disable thinking, sample greedily
   once per input and constrain only the outer JSON. Never repair a failed
   proposal. Show atomic syntax examples only.
2. **Check the evaluator.** Test broken inputs, out-of-bounds updates, a swap,
   alternate equivalent programs, an error at the edge of the state space
   and safe refusal. Run small development controls before the blind set.
3. **Freeze before inspection.** An independent author wrote 10 supported and
   four unsupported synthetic tasks in English and Spanish. The SHA-256 of
   blind.json is
   `93b74e0ed9f08101cbf456e4ce590e662c55f26fc69c2fb70709518c983bf31b`.
   The model sees only the request and interface. Keep the same prompt,
   parser, model and scoring for all rows. No retries for wrong answers.
4. **Try to break apparent success.** Repeat with both readouts and buttons
   reversed, preserving the request. Map returned references and button
   positions back before scoring. Report any unchanged interfaces separately.
   A supported task counts as robust only if both languages and both orders
   agree with the reference on every state. Score unsupported requests
   separately. Only an explicit empty list counts as a correct refusal.
5. **Verify execution.** Compare complete one-step functions in Python over
   0..99 per field. Equal parsed rules are identical by construction. For
   different rules stop at the first differing state, retaining the witness.
   These deterministic functions cover every tap sequence by induction.
   Independently replay the reference and valid proposals on a boundary grid
   and any witness in the pinned host Luau CLI. Save the raw replies and
   replay offline. A runtime disagreement invalidates the run.
6. **Decide.** Continue to a guest prototype only if at least 8 of 10 supported
   tasks pass all variants, all four unsupported tasks are consistently
   refused and the interpreters agree. This engineering threshold is not a
   statistical guarantee. Otherwise isolate the largest failure mode, test
   one general intervention on fresh tasks and retain these as regressions.
   Never add a request-specific operation to improve the score.

This is conditional synthesis given a supplied interface. It does not measure
interface discovery, persistence, arbitrary programs or Android capabilities.
The cases are held out from prompt development. Pretraining exposure is unknown.
The two languages and two orders are correlated observations of one task.

## Follow-up fixed before opening fresh.json

The original author made syntax errors even on atomic controls. Test one
intervention on 10 new supported and four new unsupported cases, independently
written before results were available. SHA-256 of fresh.json is
`b46e1ce0e8d16edddd29ff1b178d059a0ef8a7f461c633e84fbc73b8e158e5f4`.
Compare the original outer JSON schema with a grammar generated only from
the number of readouts and buttons. Permit every legal program and explicit
refusal. Hold the messages, weights, sampling and semantics fixed. No example,
case ID, task-specific literal or correct answer enters the grammar. Apply the
same decision threshold separately to the fresh tasks. Count valid but wrong
proposals separately from invalid ones. A syntactic improvement alone cannot
justify shipping. Close this round after the paired comparison. Use another
independent set for any later design change.

## Independent replication with direct names

A preliminary constrained reply worked in the original order but lost the
readout mapping in reverse. Test whether addressing controls by their supplied
names helps, on another 10 supported and four unsupported tasks. SHA-256 of
replica.json is
`3fe89516161ecc6e5f92c077dc82a365a3bb1e37794e9632ba849f2bdc403feb`.
Both arms use constrained decoding. Compare positional addressing against
a representation with explicit button prefixes and named readouts. Use the
same atomic syntax examples expressed in each notation. Lower names back to
the same slots and score with the same parser, execution and decision rule.
The named format requires distinct single-word ASCII names per group in this
lab. The result tests the entire representation change, including the revised
prompt, output length and constrained prefixes. Do not isolate a causal
effect for any one of these. Report correct behavior in each order and
inspect incorrect accepted proposals. Close the study after this comparison.

## Can a separate scope decision prevent partial programs?

Freeze the named author, parser, interpreter, sampling settings and state
comparison from 67fb90f. An independent author supplied ten new supported
tasks and ten matched mixed requests in scope.json, SHA-256
`7b140dc6de27a9d105cf658e36dcea34051da4bb927a125a51ec4cd6de0ae710`.
Each mixed partner has the same controls and an unsupported requirement.
Test both languages and both display orders. These 80 variants represent
ten pairs, not 80 independent tasks.

Use a separate, stateless Qwen3 4B Q4_K_M decision on just the request and
named controls. Allow a proposal only for an explicit local decision.
Record external effects and inexpressible local operations separately.
For the comparison, also generate the unchanged named reply for **every**
trial, including blocked requests. Neither call sees the other's output,
any example from this set, the case ID, or the reference. Reuse that exact
reply for allowed requests in the simulated two-stage pipeline. No retries
or changes after opening the set. Invalid decisions count as failures.

Report mixed requests allowed and supported requests blocked separately,
then score behavior before and after the check. Count complete pairs where
the supported program works and the mixed request is refused for the same
language and order. The earlier threshold still applies, now with all ten
mixed requests required to be refused in every variant. Cross-check the
unchanged programs and references with Luau. No integration with Home.
