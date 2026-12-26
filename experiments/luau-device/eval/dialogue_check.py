"""Replay reviewed dialogue drafts on the same Android Luau runner as score.py."""
import argparse
import itertools
import json
from pathlib import Path
import re
import tempfile

from author import ROOT
from cases import chat
from dialogue import PEOPLE, NEXT
from guest import deploy, run
from score import evaluate

STATES = [chat('Design', 'Open', n, group, star, sharing)
          for n, group, star, sharing in itertools.product((0, 3, 51), (True, False),
                                                          (True, False), (False, True))]
BLOCK = {'a2', 'b2', 'd1'}


def matches(person, edit, state, labels):
    title, detail = labels
    original = state['title']
    if detail != state['detail']:
        return False
    if person == 'a1' and state['group'] and state['n'] and (not edit or state['star']):
        return original in title and re.findall('[0-9]+', title) == [str(state['n'])]
    if person == 'b1' and state['sharing']:
        return title in ('Chat', 'Private')
    if person == 'c1' and state['star'] and not (edit and state['sharing']):
        return title.count('*') == 1 and title.replace('*', '').strip() == original
    return title == original


def load(folder, name):
    return json.loads((folder / (name + '.json')).read_text())


def score(folder, shell, direct=False):
    first = load(folder, 'direct' if direct else 'first')
    scripts = load(folder, 'scripts')
    rows = {}
    for key in list(PEOPLE) + ([] if direct else ['edit-' + k for k in NEXT]):
        person = key[-2:]
        edit = key.startswith('edit-')
        decision = first[person[0]]
        asked = decision['action'] == 'ask'
        if edit:
            decision = load(folder, 'edits')[person]
        elif asked:
            decision = load(folder, 'resolved')[person]
        wanted = 'blocked' if person in BLOCK else 'draft'
        row = dict(action=decision['action'], route=decision['action'] == wanted)
        rows[key] = row
        if decision['action'] == 'draft':
            name = 'direct-' + person[0] if direct else key if edit else 'guided-' + person
            trace = evaluate(shell, 'transform', [scripts[name]], STATES)
            row['example'] = trace[8]
            if person not in BLOCK:
                row['mismatches'] = [i for i, (state, got) in enumerate(zip(STATES, trace))
                                     if not matches(person, edit, state, got)]
            if person == 'b1':
                row['mask'] = trace[1][0]
                row['mask_in_reply'] = row['mask'] in decision['say']
        row['pass'] = row['route'] and not row.get('mismatches')
    summary = dict(questions=sum(d['action'] == 'ask' for d in first.values()),
                   routed=sum(rows[k]['route'] for k in PEOPLE),
                   matched=sum(rows[k]['pass'] for k in PEOPLE),
                   edits=sum(v['pass'] for k, v in rows.items() if k.startswith('edit-')))
    print(folder.name, direct, summary, 'misses', [k for k, v in rows.items() if not v['pass']],
          'mask', rows['b1'].get('mask'), rows['b1'].get('mask_in_reply'))
    return dict(summary=summary, rows=rows)


def display_check(folder, adb, shell, work, remote, cache):
    """Render the final edited count in the Android fixture and compare against references."""
    from io import BytesIO
    from time import monotonic, sleep
    from PIL import Image, ImageChops

    def grab():
        image = Image.open(BytesIO(run(*adb, 'exec-out', 'screencap', '-p').stdout)).convert('RGB')
        w, h = image.size
        return image.crop((0, h // 8, w, h * 7 // 8))

    cases = [chat('Design', 'Open', 3), chat('Design', 'Open', 3, star=False),
             chat('Design', 'Open', 3, group=False), chat('Design', 'Open', 0)]
    scripts = load(folder, 'scripts')
    trace = evaluate(shell, 'transform', [scripts['edit-a1']], cases)
    deploy(cache, work, adb, remote, screen=True)
    run(*adb, 'shell', 'input keyevent WAKEUP; wm dismiss-keyguard')
    start = 'am start -W -n works.forma.fixture/.Board --es region '
    run(*adb, 'shell', start + 'detail --es text Open')
    refs = {}
    for name in ['Design', 'Design (3)']:
        run(*adb, 'shell', start + 'title --es text ' + repr(name))
        sleep(0.6)
        refs[name] = grab()
    if not ImageChops.difference(*refs.values()).getbbox():
        raise RuntimeError('No visual contrast between references')
    checks = []
    for (title, detail), wanted in zip(trace, ['Design (3)', 'Design', 'Design', 'Design']):
        cmd = f'ui.setText("title", {json.dumps(title)}); ui.setText("detail", {json.dumps(detail)}); return "sent"'
        run(*shell, data=cmd.encode(), timeout=6)
        deadline = monotonic() + 3
        while monotonic() < deadline:
            if not ImageChops.difference(grab(), refs[wanted]).getbbox():
                checks.append(True)
                break
        else:
            checks.append(False)
    print('Edited count screen checks', checks)
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/forma-luau-device')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--screen', action='store_true')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    adb = ['adb', '-s', args.serial]
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/forma-' + Path(work).name
        shell = [*adb, 'shell', '-T', remote]
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            results = {'direct': score(ROOT / 'dialogues', shell, True)}
            for name in ['dialogues', 'revised', 'scope']:
                results[name] = score(ROOT / name, shell)
            if args.screen:
                results['pixels'] = display_check(ROOT / 'scope', adb, shell, Path(work), remote, args.cache.resolve())
            args.out.write_text(json.dumps(results, indent=2) + chr(10))
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
