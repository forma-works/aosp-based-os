"""A paired, synthetic dialogue trial. No phone actions or script execution here."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

# Same opening can hide different goals. Each fork sees the same first response.
OPEN = {
    'a': 'Ugh, every time I come back the group chats have gone wild. Can you help me catch up?',
    'b': 'When I show my screen, the names up top are kind of embarrassing. Can you sort that out?',
    'c': 'Just put a little star next to my favorite chats. Leave everything else alone.',
    'd': 'Can you tell me what decisions I missed in my WhatsApp groups this morning?',
}
# These are visible only to the synthetic speaker, and only after a question.
PEOPLE = {
    'a1': 'You only want a sense of how many messages you missed. Just a number by each group name when there is something unread.',
    'a2': 'You need to know what decisions people made. Numbers are useless to you. You only want a recap.',
    'b1': 'You just want a cosmetic change: replace the title with Private during screen sharing. You understand it is just one label.',
    'b2': 'You need a guarantee nobody can see chat names anywhere during sharing, even in notifications. A cosmetic change is useless.',
    'c1': 'A tiny star by the name for starred chats. You do not care which side.',
    'd1': 'You only want a recap of decisions on WhatsApp. No substitutes.',
}
NEXT = {
    'a1': 'Actually only do that for my favorite groups. How does it know when to show it?',
    'c1': 'Oh, no stars when I am showing my screen. Keep it like before the rest of the time.',
}
CONTRACT = '''You are Forma on a phone. Interpret independent spoken requests. Reply conversationally.
Only the demo chat app can be customized. You can decorate or replace its two short text labels
(name and subtitle) using unread count, group, favorite and screen sharing status. No message
contents, notifications, other apps or system privacy controls. No action has actually been applied.
Return JSON mapping each supplied ID to {"action":"ask"|"draft"|"blocked", "say":string, "plan":string}.
Use ask for one short question, draft for a supported preview with full behavior in plan, or blocked
for unavailable goals. No code in speech. Explain a rule simply if invited. Preserve prior choices.'''


def run_batch(out, name, instruction, inputs):
    path = out / (name + '.json')
    if path.exists():
        return json.loads(path.read_text())
    start = perf_counter()
    prompt = 'No tools or files. Answer only JSON. ' + instruction + chr(10) + json.dumps(inputs)
    with tempfile.TemporaryDirectory() as work:
        reply = Path(work) / 'answer'
        subprocess.run(['codex', 'exec', '--ephemeral', '--skip-git-repo-check', '--sandbox',
                        'read-only', '-o', reply, '--', prompt], cwd=work, check=True,
                       stdin=subprocess.DEVNULL, timeout=180)
        result = json.loads(reply.read_text().strip().removeprefix('```json').removesuffix('```'))
    if result.keys() != inputs.keys():
        raise ValueError('Incomplete batch ' + name)
    path.write_text(json.dumps(result, indent=2) + chr(10))
    print(name, round(perf_counter()-start, 2), 'seconds', flush=True)
    return result


BOUNDARY = """ If the request might require more access or protection than you can provide,
ask about the intended outcome before offering a narrower substitute. When the request is
clearly unsupported explain the limit directly. State scope in the spoken preview. Use * for stars.
Use generic non-identifying labels when masking, and keep spoken wording and plan consistent."""


SCOPE = """ Before drafting a privacy-related change, establish what must stay hidden and where.
If the scope is unspecified, ask whether the person wants a visual change here or protection
across other surfaces too. Do not assume the former. Skip questions for reversible cosmetic
requests without privacy implications and clearly impossible requests."""


def experiment(out, revised=False, scope=False):
    revised = revised or scope
    out.mkdir(parents=True, exist_ok=True)
    immediate = CONTRACT + (BOUNDARY if revised else '') + ' Decide now without asking a question.'
    direct = {} if revised else run_batch(out, 'direct', immediate, OPEN)
    first = run_batch(out, 'first', CONTRACT + ''' Ask only if different plausible goals would
change what you do. Decide reversible details yourself. Avoid assuming an easier substitute.''' + (BOUNDARY if revised else '') + (SCOPE if scope else ''), OPEN)
    questions = {k: dict(profile=value, opening=OPEN[k[0]], question=first[k[0]]['say'])
                 for k, value in PEOPLE.items() if first[k[0]]['action'] == 'ask'}
    final = {k: first[k[0]] for k in PEOPLE if k not in questions}
    if questions:
        answers = run_batch(out, 'speakers', '''Play each phone owner independently. Reply to their
question casually in one sentence, using their private preference. Only answer what was asked.
Return an object mapping IDs to spoken strings.''', questions)
        # Do not forward the private profile, labels or tests to the assistant.
        follow = {k: [q['opening'], q['question'], answers[k]] for k, q in questions.items()}
        final.update(run_batch(out, 'resolved', immediate, follow))
    edited = run_batch(out, 'edits', immediate, {
        k: dict(previous=final[k], user=text) for k, text in NEXT.items()})
    drafts = {stage + '-' + k: v['plan'] for stage, batch in
              [('direct', direct), ('guided', final), ('edit', edited)]
              for k, v in batch.items() if v['action'] == 'draft'}
    if drafts:
        instruction = '''Implement each independent plan in a complete short Luau script.
Return a JSON object mapping IDs to source strings. Only ui.transform("title" or "detail",
function(value, s) ... end) is available. Register at top level. Return new text or nil to preserve.
value is current text. s.n is unread count. s.group, s.star (favorite), s.sharing are booleans.
Use printable ASCII, * as star, Private as mask. Preserve unrelated text. No top level return.'''
        if revised:
            instruction = instruction.replace('Private as mask', 'honor the exact mask in the plan')
        run_batch(out, 'scripts', instruction, drafts)


if __name__ == '__main__':
    experiment(Path(sys.argv[1]), '--revised' in sys.argv, '--scope' in sys.argv)
