"""Post-hoc sensitivity check. Preserve all original answers in samples/."""
import argparse
import json
from pathlib import Path

from prompts import INTRO, GAPS, prompt, sample


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    wording = {
        INTRO[3]: "When I open a chat in either space, mark it if I've got no unread posts there.",
        GAPS[2]: "Mark my work chat if Mira wrote the post I'm looking at.",
    }
    (args.out/'wording.json').write_text(json.dumps(wording, indent=2) + '\n')
    for i in range(1, 4):
        for role in ('route', 'policy'):
            text = prompt(role, [], '')
            for old, new in wording.items():
                assert old in text
                text = text.replace(old, new)
            sample(args, f'{role}{i}', text, True)
