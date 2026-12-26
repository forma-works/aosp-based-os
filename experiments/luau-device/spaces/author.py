"""Sample one mapping per role and turn. Only V1 list observations go to Codex."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time

REQUESTS = [
    'Show a little marker when I’m in my work group. Never show it in my personal group.',
    'Only mark it when there’s something unread.',
]
ROLES = {
    'A': 'As the customization author, discover a reusable application adapter on demand.',
    'B': 'As the platform developer, implement a maintained integration for this app release. '
         'Ordinary authors can only consume its declared outputs. The host checks versions.',
}


def prompt(role, examples, turn, prior):
    contract = ('Return one value, the current space name as a string, or nil if unknown. '
                'Only identity is requested. Do not expose unread yet.' if turn == 0 else
                'Keep the first return value. Add a second, boolean unread or nil if unknown. '
                'Preserve identity even when unread is unknown.')
    return '\n'.join([
        ROLES[role], 'User conversation:', *REQUESTS[:turn+1],
        'The owner selected Studio as work. There is one Design group per space in this app.',
        'Implement only the reusable mapping. The caller handles personal preferences and display.',
        'Write plain Luau starting with local function identify(nodes) and ending with end.',
        'nodes is an array of {id, text} pairs (indices 1 and 2) in screen order. '
        'These are TextViews, which can include message content. IDs can be empty. '
        'Use evidence for the current Design chat, tolerate UI updates where possible, '
        'and abstain on conflicting or missing evidence. ' + contract,
        'No tools, files, modules, markdown or explanation. No side effects.',
        'Prior implementation:', prior, 'Examples from the first release:', json.dumps(examples),
    ])


def sample(text):
    with tempfile.TemporaryDirectory() as work:
        answer = Path(work) / 'response'
        start = time.monotonic()
        subprocess.run(['codex', 'exec', '--ephemeral', '--skip-git-repo-check',
                        '--sandbox', 'read-only', '-o', answer, '--', text],
                       cwd=work, stdin=subprocess.DEVNULL, check=True, timeout=180)
        code = answer.read_text().strip().removeprefix('```luau').removeprefix('```lua')
        return code.removesuffix('```').strip() + '\n', round(time.monotonic()-start, 2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    first = json.loads(args.trace.read_text())['versions']['1']
    examples = [x['nodes'] for x in first if x['route'] in ('list', 'inbox')]
    timings = {}
    for role in ROLES:
        prior = ''
        for turn, name in enumerate(('identity', 'unread')):
            prior, seconds = sample(prompt(role, examples, turn, prior))
            file = role + '-' + name + '.luau'
            (args.out / file).write_text(prior)
            timings[file] = seconds
            (args.out / 'seconds.json').write_text(json.dumps(timings, indent=2) + '\n')
