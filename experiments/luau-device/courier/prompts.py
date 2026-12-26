"""Only public examples and current requests enter these prompts."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter

INTRO = [
    "Mark my work chat.",
    "Only mark work when there's something unread.",
    "Mark Family instead, still only when unread.",
    "Show me which chats I've caught up on, in both spaces.",
]
GAPS = [
    "Mark work when I have at least five unread messages.",
    "Flag my work chat if it's muted.",
    "Mark work if Mira wrote the latest visible post.",
    "Mark work when the topic is Travel.",
]
# Other tasks are loaded only for the separate policy trial, never for reader generation.
LATER = [
    "Make that ten unread instead of five, still just work.",
    "Keep the five-unread work rule, but skip muted chats.",
    "Actually, undo just the mute exception. Keep the threshold and work scope.",
    "Do the muted marker only for Family instead of work.",
    "In either space, mark posts from Mira when the topic is Travel.",
    "Mark work if it's Travel and there's something unread.",
    "Mark work if everyone has read my last post.",
    "Move the message box to the top of the chat.",
]
CONTEXT = """The owner chose Studio as work. The only other space is Family.
There is one Design group per space. The only action is deciding whether a marker should be on.
No tools, files, modules, markdown or explanation. Return only the specified answer."""
BASE = "space is Studio or Family. unread is a boolean (one or more)."
FIELDS = """count is the exact nonnegative number of unread posts, muted a boolean,
sender the current visible post author's name, topic the conversation topic string."""
RULES = """Write only one Luau function starting local function read(nodes) and ending with end.
nodes is an ordered array of pairs {id, text} (1-based), visible Android TextViews.
Return a single table with exactly these possible keys: """ + FIELDS + """
Extract reusable facts independently of user preferences. Omit unknown or conflicting facts.
Do not infer facts from message bodies. Consider each element disappearing separately.
Preserve the contract when incidental layout changes. Read only the current chat.
Use a short straight-line implementation. Only loops allowed: for i, row in ipairs(nodes) do ...
No helper functions, globals, side effects, chained calls, recursion or calls except ipairs,
tonumber and basic string methods. At most 3000 bytes."""
TASKS = INTRO + GAPS + LATER


def prompt(role, versions, prior):
    if role == 'route':
        return '\n'.join([CONTEXT, 'The frozen contract is ' + BASE,
                          'For each independent request return "ready", "missing" (new data needed), '
                          'or "action" (unsupported action). Return one JSON array of 8 strings.',
                          json.dumps(INTRO + GAPS)])
    if role == 'policy':
        return '\n'.join([CONTEXT, BASE, FIELDS,
            'Translate each request into one Luau boolean expression using only the listed '
            'fields as s.space etc., integers, quoted strings, comparisons, parentheses, '
            'not, and, or. The caller guarantees all relevant fields exist. '
            'Each request is independent and includes its scope. Use "missing" for unavailable '
            'data and "action" for unsupported actions. Return a JSON array of 16 strings.',
            json.dumps(TASKS)])
    if role == 'A':
        job = 'As the customization author extend your app adapter for these requests:\n' + json.dumps(GAPS)
    else:
        job = 'As platform developer implement a versioned integration for these new facts:\n' + FIELDS
    pieces = [CONTEXT, 'Existing contract handled separately: ' + BASE, job, RULES]
    for v, examples in enumerate(versions, 1):
        pieces += [f'Release {v}, four examples:', json.dumps(examples)]
    if prior:
        pieces += ['The app updated. Return a replacement supporting both releases.', prior]
    return '\n'.join(pieces)


def generate(task):
    with tempfile.TemporaryDirectory() as work:
        reply = Path(work) / 'response'
        start = perf_counter()
        proc = subprocess.run(['codex', 'exec', '--ephemeral', '--skip-git-repo-check',
                               '--sandbox', 'read-only', '-o', reply, '--', task],
                              cwd=work, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=180, check=True)
        elapsed = round(perf_counter()-start, 2)
        log = proc.stderr.splitlines()
        if 'exec' in log:
            raise RuntimeError('Tool use in author session')
        model = next((line[6:].strip() for line in log if line.startswith('model:')), 'unreported')
        code = reply.read_text().strip()
        if code.startswith('```'):
            code = code.split('\n', 1)[1].removesuffix('```').strip()
        return code, dict(seconds=elapsed, model=model)


def sample(args, name, task, is_json=False):
    path = args.out / (name + ('.json' if is_json else '.luau'))
    if path.exists():
        return path.read_text()
    code, meta = generate(task)
    if is_json:
        code = json.dumps(json.loads(code), indent=2)
    times = args.out / 'times.json'
    data = json.loads(times.read_text()) if times.exists() else {}
    data[name] = meta
    times.write_text(json.dumps(data, indent=2) + '\n')
    path.write_text(code + '\n')
    print(args.out.name, name, meta, flush=True)
    return code


def main(args):
    args.out.mkdir(exist_ok=True, parents=True)
    roles = ['A', 'B'] if not args.reverse else ['B', 'A']
    sample(args, 'route', prompt('route', [], ''), True)
    for v in (1, 2):
        versions = [json.loads((args.trace / f'v{i}.json').read_text())[:4] for i in range(1, v+1)]
        for role in roles:
            prior = (args.out / f'{role}1.luau').read_text() if v == 2 else ''
            sample(args, f'{role}{v}', prompt(role, versions, prior))
        roles.reverse()
    sample(args, 'policy', prompt('policy', [], ''), True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--reverse', action='store_true')
    main(parser.parse_args())
