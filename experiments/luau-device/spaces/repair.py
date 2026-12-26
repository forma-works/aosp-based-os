"""One proposed repair per role. V3, notifications and the judge stay out of the prompt."""
import argparse
import json
from pathlib import Path

from author import prompt, sample


DEPENDENCIES = """Before deciding, mentally remove each observed element in turn. Which facts
must remain true for identity? Which are only incidental to one layout? Require positive evidence
for each returned fact. Avoid unnecessary dependencies. Preserve abstention on ambiguity and
never use message content as proof of identity. Return only the implementation."""


def propose(trace, samples, dest, dependencies):
    dest.mkdir(exist_ok=False)
    versions = json.loads(trace.read_text())['versions']
    examples = [[e['nodes'] for e in versions[v] if e['route'] in ('inbox', 'list')]
                for v in ('1', '2')]
    timing = {}
    for role in ('A', 'B'):
        prior = (samples / f'{role}-unread.luau').read_text()
        task = prompt(role, examples[0], 1, prior)
        task += '\nThe application updated. Preserve the existing contract on both releases. '
        task += 'Here are current examples from the second release.\n' + json.dumps(examples[1])
        if dependencies:
            task += chr(10) + DEPENDENCIES
        code, elapsed = sample(task)
        (dest / f'{role}.luau').write_text(code)
        timing[role] = elapsed
        (dest / 'seconds.json').write_text(json.dumps(timing, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    parser.add_argument('samples', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--dependencies', action='store_true', help='Exploratory prompt after V4')
    args = parser.parse_args()
    propose(args.trace, args.samples, args.out, args.dependencies)
