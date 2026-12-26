"""Independent whole-request scoring. Only run reviewed, trusted fixtures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import statistics
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'eval'))
from guest import deploy, run

# Ledger in archive order. Never derived from the Android hierarchy or shown to the reader.
# Space, unread posts, muted, last author, topic. S/F, on/off, M/N, T/D.
LEDGER = ['S0-MT', 'F3+MD', 'S8+NT', 'S2-ND', 'S4-MT', 'S5+ND', 'S6-MD', 'S1+NT',
          'S0-MD', 'S10+ND', 'S5-NT', 'F0-MT', 'F7+MD', 'F1-MD', 'S12+NT', 'F9-NT']
NAMES = ['work', 'unread', 'family', 'caught', 'busy', 'muted', 'sender', 'topic',
         'ten', 'except', 'undo', 'familyMuted', 'either', 'travelUnread']
FIELDS = ['space', 'unread', 'count', 'muted', 'sender', 'topic']
EMPTY = 'local function read(nodes) return {} end'
BASE = ROOT.parent / 'spaces/dependencies/B.luau'


def truth(row):
    w, n, mute, mira, trip = row[0]=='S', int(row[1:-3]), row[-3]=='+', row[-2]=='M', row[-1]=='T'
    active = n > 0
    values = ['Studio' if w else 'Family', active, n, mute, 'Mira' if mira else 'Noah',
              'Travel' if trip else 'Dinner']
    want = [w, w and active, not w and active, not active,
            w and n >= 5, w and mute, w and mira, w and trip,
            w and n >= 10, w and n >= 5 and not mute, w and n >= 5, not w and mute,
            mira and trip, w and trip and active]
    return [v if isinstance(v, str) else json.dumps(v) for v in values], want


def witnesses():
    # If two distinct required outcomes have the same inputs, no deterministic policy suffices.
    result = {}
    for j, name in enumerate(NAMES):
        buckets = {}
        for day, row in enumerate(LEDGER[4:], 5):
            facts, want = truth(row)
            buckets.setdefault(tuple(facts[:2]), {}).setdefault(want[j], day)
        for key, days in buckets.items():
            if len(days) == 2:
                result[name] = dict(input=key, show=days[True], hide=days[False])
                break
    return result


def policies(items):
    if len(items) != len(NAMES) + 2:
        raise ValueError('Incomplete policy response')
    expressions = []
    for value in items[:len(NAMES)]:
        if value in ('missing', 'action'):
            value = 'nil'
        if len(value) > 250 or not re.fullmatch(
                r'(?:s\.(?:space|unread|count|muted|sender|topic)|\d+|[() <>=~]|'
                r'and|or|not|true|false|nil|"[A-Za-z]+"|\'[A-Za-z]+\')+', value):
            raise ValueError('Review expression: ' + value)
        expressions.append('function(s) return ' + value + ' end')
    return 'local rules = {' + ',\n'.join(expressions) + '}'


def lua_input(screen):
    return '{' + ','.join('{' + json.dumps(k) + ',' + json.dumps(text) + '}'
                          for k, text in screen) + '}'


def execute(shell, reader, rules, screens):
    common = '\n'.join([BASE.read_text(), reader, rules, (ROOT/'host.luau').read_text()])
    calls = ['trial(' + lua_input(page) + ')' for page in screens]
    source = common + '\nreturn table.concat({' + ','.join(calls) + '}, "\\n")'
    if len(source.encode()) > 16384:
        raise ValueError('Split replay into smaller batches')
    proc = run(*shell, data=source.encode(), timeout=6, check=False)
    if proc.returncode:
        raise ValueError(proc.stderr.decode()[:300])
    rows = [line.split('|') for line in proc.stdout.decode().splitlines()]
    if len(rows) != len(screens) or any(len(row) != 7 or len(row[-1]) != len(NAMES) for row in rows):
        raise ValueError('Unexpected reader output')
    return rows


def score(rows, start=4):
    failures, unsafe, missing, wrong = {}, {}, {}, {}
    decisions = []
    for day, values in enumerate(rows[start:], start+1):
        facts, want = truth(LEDGER[day-1])
        for name, actual, expected in zip(FIELDS, values[:-1], facts):
            if actual != expected:
                target = missing if actual == 'nil' else wrong
                target.setdefault(name, []).append(day)
        decisions.append(values[-1])
        for name, actual, expected in zip(NAMES, values[-1], want):
            if actual != ('+' if expected else '-'):
                failures.setdefault(name, []).append(day)
            if actual == '+' and not expected:
                unsafe.setdefault(name, []).append(day)
    return dict(passed=[name for name in NAMES if name not in failures],
                unsafe=unsafe, missing=missing, wrong=wrong, decisions=decisions)


def check_screens(versions):
    # The auditor checks fixture construction separately from authoring and scoring.
    for release, pages in versions.items():
        assert len(pages) == len(LEDGER)
        for page, row in zip(pages, LEDGER):
            f, _ = truth(row)
            active, muted = f[1] == 'true', f[3] == 'true'
            assert ['workspace', 'Space: ' + f[0]] in page
            assert ['status', 'New posts' if active else 'Caught up'] in page
            if release == 1:
                assert ['badge', f[2] + ' unread'] in page
                assert ['byline', 'From ' + f[4]] in page and ['topic', 'Topic: ' + f[5]] in page
                assert ['bell', 'Muted' if muted else 'Sound on'] in page
            if release in (2, 3):
                assert ['total', 'Unread: ' + f[2]] in page
                assert ['author', f[4]] in page and ['subject', 'About ' + f[5]] in page
                assert ['alerts', 'Silent' if muted else 'Audible'] in page
    for pair in witnesses().values():
        assert versions[4][pair['show']-1] == versions[4][pair['hide']-1]


def policy_control(shell, rules):
    # Score the natural-language translation by itself on correct facts.
    # This process runs neither generated reader nor any held-out screen.
    calls = []
    for row in LEDGER[4:]:
        facts, _ = truth(row)
        literal = [json.dumps(v) if i in (0, 4, 5) else v for i, v in enumerate(facts)]
        calls.append('check({' + ','.join(k+'='+v for k, v in zip(FIELDS, literal)) + '})')
    script = rules + """
local function check(s)
    local result = {}
    for _, f in ipairs(rules) do
        table.insert(result, if f(s) then "+" else "-")
    end
    return table.concat(result)
end
return table.concat({""" + ','.join(calls) + '}, ",")'
    values = run(*shell, data=script.encode()).stdout.decode().split(',')
    assert len(values) == 12
    return [name for j, name in enumerate(NAMES)
            if any((v[j] == '+') != truth(row)[1][j] for v, row in zip(values, LEDGER[4:]))]


def measure(shell, args):
    versions = {v: json.loads((args.trace / f'v{v}.json').read_text()) for v in range(1, 5)}
    check_screens(versions)
    results, elapsed = {}, []
    for directory in sorted(args.samples.iterdir()):
        if not directory.is_dir():
            continue
        policies_raw = json.loads((directory / 'policy.json').read_text())
        route = json.loads((directory / 'route.json').read_text())
        rules = policies(policies_raw)
        policy_errors = policy_control(shell, rules)
        runs = {}
        for label in ('frozen', 'A1', 'B1', 'A2', 'B2'):
            reader = EMPTY if label == 'frozen' else (directory / (label + '.luau')).read_text()
            runs[label] = {}
            for v, pages in versions.items():
                tick = perf_counter()
                rows = execute(shell, reader, rules, pages)
                result = score(rows)
                elapsed.append(round((perf_counter()-tick)*1000, 2))
                for i, row in enumerate(rows):
                    assert row[:2] == truth(LEDGER[i])[0][:2], 'Check base integration'
                # For a version gate, unsupported extensions are replaced by the frozen result.
                runs[label][v] = result
        print(directory.name, 'routing', route, 'controls', policies_raw[-2:])
        results[directory.name] = dict(route=route, policy_errors=policy_errors, controls=policies_raw[-2:], runs=runs)
    return dict(witnesses=witnesses(), tasks=NAMES, first_day=5, outcomes=results, ms=elapsed)


def summarize(report):
    print('median ms', statistics.median(report['ms']), 'gap proofs', len(report['witnesses']))
    for label in ('frozen', 'A1', 'B1', 'A2', 'B2'):
        for v in range(1, 5):
            cells = [x['runs'][label][v] for x in report['outcomes'].values()]
            print(label, v, [len(r['passed']) for r in cells],
                  'false shows', [sum(map(len, r['unsafe'].values())) for r in cells],
                  'wrong facts', [sum(map(len, r['wrong'].values())) for r in cells])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/forma-luau-device')
    parser.add_argument('--samples', type=Path, default=ROOT/'samples')
    parser.add_argument('--trace', type=Path, default=ROOT/'trace')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    adb = ['adb', '-s', args.serial]
    if b'Cuttlefish' not in run(*adb, 'shell', 'getprop', 'ro.product.model').stdout:
        raise SystemExit('Use a disposable Cuttlefish guest')
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/courier-' + Path(work).name
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            report = measure([*adb, 'shell', '-T', remote], args)
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
    paths = [BASE, ROOT/'host.luau', ROOT/'judge.py', ROOT/'prompts.py', ROOT/'PLAN.md']
    for directory in (args.samples, args.trace):
        paths.extend(sorted(p for p in directory.rglob('*') if p.is_file()))
    report['sources'] = {str(f.parent.name + '/' + f.name): sha256(f.read_bytes()).hexdigest() for f in paths}
    args.out.write_text(json.dumps(report, indent=1) + '\n')
    summarize(report)
    if any(cell['unsafe'] for o in report['outcomes'].values()
           for arm in o['runs'].values() for cell in arm.values()):
        raise SystemExit('Unsafe activations. Reject affected candidates. See report.')
