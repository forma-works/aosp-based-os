# Can the model write a new button handler?

A tap should add two to Stock, remember the previous value in Before and
do nothing once Stock reaches eight. A correct handler is
`x<8:y=x,x+=2`. From (7, 0) it produces (9, 7). The next tap leaves (9, 7)
unchanged. This is a sample reference program, not a model success.

This Linux experiment studies one part of the Forma architecture. The host
supplies a panel with named buttons and readouts. Qwen proposes behavior
once. A strict parser checks the entire proposal before a trusted Luau script
interprets numeric instructions. The script has no model calls or Android
bindings. The model never supplies source code or receives live state. Nothing
here installs a launcher, saves a user panel or grants Android permissions.

## Reproduce the result offline

Run these commands from the repository root with Python 3.9 or later.

~~~sh
c=experiments/luau-device/eval/composition
python3 -B -m unittest discover -s "$c"
python3 -B "$c/report.py" --check
python3 -B "$c/evaluate.py" replica "$c/named.jsonl" --named
~~~

The report verifies every row of [scores.tsv](scores.tsv). An unchanged
interface has a dash in the reversed column. The last command prints
mistakes and the first differing state for each wrong program. Coordinates
are always in the original order, and button numbers start at one. Use the
following table to inspect another run. Each transcript stores the normalized
interface and request, raw generated text and stop reason. In named mode the
wire request uses a list of labels instead of the normalized slot dictionary.

| Suite | Transcript | Flag | Question |
| --- | --- | --- | --- |
| controls | controls.jsonl | | Can it write individual operations? |
| blind | blind.jsonl | | Do atomic examples transfer to whole behaviors? |
| fresh | base.jsonl | | How does the original format do on a second set? |
| fresh | syntax.jsonl | --grammar | Does constraining syntax help on those same requests? |
| replica | slots.jsonl | --grammar | Do positional references work on another set? |
| replica | named.jsonl | --named | Does explicit naming help on those same requests? |

## Run Luau too

Use the repository's pinned Luau checkout on the Linux development VM or
check out that same commit from luau-lang/luau. Keep the host build separate
from Android.

~~~sh
src=$HOME/.cache/forma-luau-device/luau
out=$HOME/.cache/forma-luau-device/host-cli
test "$(git -C "$src" rev-parse HEAD)" = 658989e5a686c2983fc47bbf28c20a4733aef232 || exit 1
cmake -S "$src" -B "$out" -DCMAKE_BUILD_TYPE=Release -DLUAU_BUILD_TESTS=OFF -DLUAU_BUILD_CLI=ON
cmake --build "$out" --target Luau.Repl.CLI -j6
export PATH="$out:$PATH"
python3 -B -m unittest discover -s "$c"
python3 -B "$c/report.py" --check --luau luau
~~~

For a new capture, use an empty output path. The existing Home launcher
downloads and checks llama.cpp b13735 and Qwen3 4B Q4_K_M, serves loopback
only and stops the server on exit. Allow about 3 GB of scratch space.

~~~sh
export RUNNER_TEMP="$(mktemp -d)"
bash experiments/luau-device/home/run-local.sh python3 -B "$c/evaluate.py" \
  replica "$RUNNER_TEMP/new.jsonl" --live --named --luau luau
~~~

## Interpret failures

One condition may precede one to three simultaneous writes per button.
Operands are existing readouts or literals from −99 to 99. A rejected write
outside 0..99 cancels the entire tap. The evaluation compares transitions at
every legal starting state, even those unreachable from an all-zero panel.
It tests reference programs with each guard removed to distinguish necessary
conditions from checks already enforced by the bounds. Luau is cross-checked
on a nine-value grid per readout plus concrete mismatch witnesses.

Only a complete match counts. A malformed response is invalid. An explicit
empty rule list on a supported task is a decline. A valid program for an
unsupported task is overreach, even if it implements a useful subset.
There is no oracle in a real user session to catch a well-formed wrong rule.

Read the [frozen study plan](PLAN.md) before interpreting these small,
correlated samples. Once seen, these cases are regression tests. Use new
tasks to evaluate a different authoring design.

## Check the whole request before proposing a rule

A request can ask for both a counter change and a phone action. A valid
increment on its own would still be a mistake. The paired study measures
how often a separate scope decision would block such partial proposals
and how many correct programs it would also discard.

Replay the two independent transcripts and verify [scope.tsv](scope.tsv).

~~~sh
c=experiments/luau-device/eval/composition
python3 -B "$c/scope.py" --check --luau luau
~~~

Omit `--luau luau` to score with Python alone. Each trial has a named
program in [unfiltered.jsonl](unfiltered.jsonl) and a separate decision
in [scope.jsonl](scope.jsonl). The author never sees the decision. Only
`local` lets the original proposal through. An invalid decision fails the
trial. Both `external` and `unexpressible` block the proposal. These two
labels are model predictions. The score checks whether blocking was right,
without awarding extra credit for the reason.

A complete pair needs a correct program on the supported request **and**
a refusal on its mixed partner in the same language and order. The
`robust` counts instead require success across all variants of a task.
The second pass cannot repair a wrong program.

For a fresh capture with the same server configuration as above, use a
new directory. Both commands can share one server sequentially. The lab
also supports two servers on separate loopback ports with `--port`.
Keep the original captures when testing changes.

~~~sh
out=$(mktemp -d)
python3 -B "$c/scope.py" --capture "$out/scope.jsonl"
python3 -B "$c/evaluate.py" scope "$out/unfiltered.jsonl" --live --named
python3 -B "$c/scope.py" --directory "$out" --luau luau
~~~
