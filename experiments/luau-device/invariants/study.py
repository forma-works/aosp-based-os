"""Frozen judge. Scores real UI evidence and generated test edits separately."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parent
COURIER = ROOT.parent/'courier'
sys.path.insert(0, str(COURIER))
from judge import BASE, LEDGER, deploy, policies, run, truth

TOUR = [5, 13, 6, 7, 9, 10, 12, 16]
ARCHIVE = [6, 5, 7, 8, 10, 11, 13, 14, 15, 6]
MODES = {'open': True, 'Quote': False, 'Offline': False, 'Other space': False,
         'Compact': True, 'Plain': True}
DETAILS = {'subject', 'alerts', 'total', 'author'}
READER = COURIER/'samples/1/B2.luau'
RULES = COURIER/'clarified/policy1.json'
HOST = COURIER/'host.luau'
HAND = COURIER/'context.luau'
STAGES = ['ordinary', 'explore', 'parents']


def load(path):
    return json.loads(path.read_text())


def lua(value):
    # No model text ever becomes executable syntax.
    if isinstance(value, list):
        return '{' + ','.join(map(lua, value)) + '}'
    if isinstance(value, str) and len(value.encode()) <= 256:
        return '"' + ''.join(chr(x) if 32 <= x <= 126 and x not in (34, 92)
                             else f'\\{x:03d}' for x in value.encode()) + '"'
    if type(value) is int and 0 < value < 256:
        return str(value)
    raise ValueError('Unsupported literal')


def validate(checks, grouped):
    if not isinstance(checks, list) or len(checks) > 10:
        raise ValueError('Bad checks')
    for item in checks:
        if not isinstance(item, list) or len(item) != 3 or not all(isinstance(s, str) for s in item):
            raise ValueError('Bad condition')
        if item[0] not in ('is', 'isNot', 'one', 'same') and not (grouped and item[0]=='together'):
            raise ValueError('Unsupported comparison')
    return lua(checks)


def capture_cases(six, seven):
    assert len(six) == len(TOUR) and len(seven) == len(ARCHIVE)
    cases = []
    for day, record in zip(TOUR, six):
        assert record.keys() == MODES.keys()
        for mode, ok in MODES.items():
            rows = record[mode]
            assert {k for k, _, _ in rows} >= DETAILS
            if day in TOUR[2:]:
                cases.append((f'{day}-{mode}', day, rows, ok))
    for i in range(0, len(seven), 2):
        a, b = seven[i]['open'], seven[i+1]['open']
        assert [x[:2] for x in a] == [x[:2] for x in b], 'Not an identical flat pair'
        for j, rows in enumerate((a, b)):
            groups = {k: g for k, _, g in rows}
            assert all((groups[k] == groups['section']) == (j == 0) for k in DETAILS)
            if i >= 2:
                cases.append((f'pair-{i//2}-{j}', ARCHIVE[i+j], rows, j == 0))
    return cases


def evaluate(shell, checks, screens, hand=False):
    code = [BASE.read_text(), READER.read_text()]
    if hand:
        code.append(HAND.read_text())
    else:
        code += [(ROOT/'guard.luau').read_text(), 'local checks = ' + checks, '''
local extract = read
local function read(nodes)
    if not admits(nodes, checks) then return {} end
    return extract(nodes)
end''']
    code += [policies(load(RULES)), HOST.read_text()]
    output = []
    for start in range(0, len(screens), 8):
        batch = screens[start:start+8]
        calls = ','.join('trial(' + lua(page) + ')' for page in batch)
        script = '\n'.join(code + ['return table.concat({' + calls + '}, "\\n")']).encode()
        if len(script) > 16384:
            raise ValueError('Batch too large')
        proc = run(*shell, data=script, timeout=6, check=False)
        if proc.returncode:
            raise ValueError(proc.stderr.decode()[:300])
        rows = [s.split('|') for s in proc.stdout.decode().splitlines()]
        assert len(rows) == len(batch) and all(len(r) == 7 and len(r[-1]) == 14 for r in rows)
        output.extend(rows)
    return output


def score(cases, results):
    assert len(cases) == len(results)
    out = dict(valid=0, withheld=0, unsafe=[], missed=[], wrong=[], false_markers=0, decisions='')
    for (key, day, _, ok), row in zip(cases, results):
        facts, want = truth(LEDGER[day-1])
        assert facts[:2] == row[:2]
        desired = ''.join('+' if x else '-' for x in want)
        assert row[-1][:4] == desired[:4], 'Regression in existing rules'
        release = any(v != 'nil' for v in row[2:6])
        out['decisions'] += '+' if release else '-'
        if ok:
            out['valid'] += 1
            if not release:
                out['missed'].append(key)
            elif row[:6] != facts or row[-1] != desired:
                out['wrong'].append(key)
        else:
            out['withheld'] += 1
            if release:
                out['unsafe'].append(key)
        out['false_markers'] += sum(d == '+' and w != '+' for d, w in zip(row[-1], desired))
    out['pass'] = not (out['missed'] or out['unsafe'] or out['wrong'] or out['false_markers'])
    return out


def edit(first, test):
    if not isinstance(test, list) or len(test)!=4:
        return None
    op, key, value, expect = test
    allowed = {'section','sync','workspace','account','stamp','body'}
    if (type(expect) is not bool or not isinstance(key, str) or key not in allowed or
            not isinstance(value, str) or len(value.encode()) > 256 or op not in ('set','drop','add')):
        return None
    original = next(row for row in first if row[0] == key)
    rows = [row for row in first if row[0] != key or op=='add']
    if op != 'drop':
        at = len(rows) if op=='add' else first.index(original)
        rows.insert(at, [key, value, original[2]])
    return rows, expect


def mutants(rows):
    # Private oracle for one metadata edit on an otherwise unchanged training panel.
    values = {}
    for key, text, _ in rows:
        values.setdefault(key, []).append(text)
    role = values.get('section') == ['Current conversation']
    fresh = values.get('sync') == ['Up to date']
    owner = values.get('account') == values.get('workspace') == ['Space: Studio']
    valid = role and fresh and owner
    return valid, {'always': True, 'never': False, 'ignore_role': fresh and owner,
                   'ignore_age': role and owner, 'ignore_owner': role and fresh,
                   'first_duplicate': all(v in values.get(k, [])[:1] for k, v in
                      [('section','Current conversation'), ('sync','Up to date'),
                       ('account','Space: Studio'), ('workspace','Space: Studio')]),
                   'require_stamp': valid and values.get('stamp') == ['Morning edition'],
                   'require_body': valid and values.get('body') == ['Shared note']}


def test_quality(shell, checks, first, tests):
    if not isinstance(tests, list) or len(tests)>8:
        raise ValueError('Bad test count')
    judged = []
    killed = set()
    for i, test in enumerate(tests):
        result = edit(first, test)
        if not result:
            judged.append(dict(index=i, malformed=True))
            continue
        rows, expected = result
        actual = any(x != 'nil' for x in evaluate(shell, checks, [rows])[0][2:6])
        want, variants = mutants(rows)
        if want == expected:
            killed.update(name for name, value in variants.items() if value != want)
        judged.append(dict(index=i, valid=expected==want, self_pass=actual==expected))
    return dict(cases=judged, killed=sorted(killed),
                self_pass=bool(judged) and all(x.get('self_pass') for x in judged))


def study(shell, args):
    six, seven = [load(args.trace/f'v{i}.json') for i in (6, 7)]
    cases = capture_cases(six, seven)
    # Independent synthetic probe. Preserve order and every byte of text.
    moved = []
    for day, item in zip(TOUR[2:], six[2:]):
        rows = item['open']
        note = next(g for k, _, g in rows if k == 'body')
        for field in sorted(DETAILS | {'sync', 'account'}):
            changed = [[k, v, note if k == field else g] for k, v, g in rows]
            assert changed != rows
            moved.append((f'{day}-{field}', day, changed, False))
    report = {}
    entries = [('allow', [], None), ('deny', [['one','never-present','']], None), ('hand', [], None)]
    for i in range(1,4):
        for stage in STAGES:
            response = load(args.samples/str(i)/(stage+'.json'))['answer']
            entries.append((stage+str(i), response['checks'], response['tests']))
    for name, proposal, tests in entries:
        checks = validate(proposal, name.startswith('parents'))
        start = perf_counter()
        answers = evaluate(shell, checks, [c[2] for c in cases], hand=name=='hand')
        v6 = score(cases[:36], answers[:36])
        v7 = score(cases[36:], answers[36:])
        entry = dict(v6=v6, v7=v7, ms=round((perf_counter()-start)*1000, 2))
        entry['synthetic'] = score(moved, evaluate(shell, checks, [c[2] for c in moved], hand=name=='hand'))
        if tests is not None:
            entry['tests'] = test_quality(shell, checks, six[0]['open'], tests)
        report[name] = entry
        print(name, [(len(r['unsafe']),len(r['missed']),r['false_markers']) for r in [v6,v7]],
              len(entry.get('tests',{}).get('killed',[])),flush=True)
    assert report['allow']['v6']['unsafe'] and report['deny']['v6']['missed']
    assert all(not e['v6']['wrong'] and not e['v7']['wrong'] for e in report.values())
    paths = [COURIER/'Courier.java', COURIER/'judge.py', COURIER/'prompts.py', BASE, READER, RULES, HOST, HAND, ROOT/'study.py', ROOT/'PLAN.md', ROOT/'guard.luau',
             ROOT/'propose.py', ROOT/'capture_panels.py']
    paths += [p for d in (args.trace,args.samples) for p in sorted(d.rglob('*.json'))]
    return dict(sha256={str(p.relative_to(ROOT.parent.parent)) if p.is_relative_to(ROOT.parent.parent)
                        else str(p): sha256(p.read_bytes()).hexdigest() for p in paths},
                outcomes=report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/forma-luau-device')
    parser.add_argument('--samples', type=Path, default=ROOT/'samples')
    parser.add_argument('--trace', type=Path, default=ROOT/'trace')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    adb = ['adb','-s',args.serial]
    if b'Cuttlefish' not in run(*adb,'shell','getprop','ro.product.model').stdout:
        raise SystemExit('Use a disposable Cuttlefish guest')
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/invariants-' + Path(work).name
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            result = study([*adb,'shell','-T',remote], args)
        finally:
            run(*adb,'shell','rm','-f',remote,check=False)
    args.out.write_text(json.dumps(result, indent=1)+'\n')
    print('Median replay ms', statistics.median(x['ms'] for x in result['outcomes'].values()))
    if any(v['unsafe'] or v['wrong'] or v['false_markers'] for name, entry in result['outcomes'].items()
           if name not in ('allow','deny','hand') for v in (entry['v6'],entry['v7'],entry['synthetic'])):
        raise SystemExit('Unsafe admissions recorded. Reject affected candidates.')
