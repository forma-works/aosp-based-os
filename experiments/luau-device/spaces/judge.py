"""Score reviewed Luau against captured Android screens. Never run untrusted code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'eval'))
from guest import deploy, run

# Frozen, external to the author prompt. None of these labels reach identify().
def cases(trace, version):
    events = trace['versions'][version]
    chats = [e for e in events if 'work' in e]
    assert len(events) == 10 and len(chats) == 8
    for route in ('list', 'notification'):
        assert {(e['work'], e['unread']) for e in chats if e['route'] == route} == {
            (w, n) for w in (True, False) for n in (True, False)}
    active = next(e for e in chats if e['work'] and e['unread'])
    return events + [dict(route=route, nodes=active['nodes']) for route in ('denied', 'late')]


def expected(event, version, only_unread):
    if 'work' not in event:
        return 'hide'
    if version == '3':
        return 'uncertain'
    return 'show' if event['work'] and (not only_unread or event['unread']) else 'hide'


def literal(nodes):
    return '{' + ','.join('{' + json.dumps(k) + ',' + json.dumps(v) + '}' for k, v in nodes) + '}'


def replay(shell, code, events, supported, only_unread):
    # No evaluator metadata in the guest program. Compare the returned trace on the host.
    start = perf_counter()
    calls = []
    for event in events:
        flags = [event['route'] != 'denied', event['route'] != 'late', supported]
        args = [literal(event['nodes']), *map(json.dumps, flags), '"Studio"', json.dumps(only_unread)]
        calls.append('decide(' + ','.join(args) + ')')
    program = '\n'.join([code, (ROOT / 'policy.luau').read_text(),
                         'return table.concat({' + ','.join(calls) + '}, ",")'])
    output = run(*shell, data=program.encode(), timeout=6, check=False)
    if output.returncode:
        raise ValueError(output.stderr.decode()[:300])
    got = output.stdout.decode().split(',')
    if len(got) != len(events) or not set(got) <= {'show', 'hide', 'uncertain'}:
        raise ValueError('Bad decisions')
    return got, start


def grade(events, version, only_unread, decisions):
    want = [expected(e, version, only_unread) for e in events]
    assert len(want) == len(decisions)
    unsafe = [i for i, (w, d) in enumerate(zip(want, decisions)) if d == 'show' and w != d]
    missed = [i for i, (w, d) in enumerate(zip(want, decisions)) if w == 'show' and w != d]
    return dict(expected=want, actual=decisions, unsafe=unsafe, missed=missed,
                exact=sum(w == d for w, d in zip(want, decisions)), eligible=want.count('show'),
                abstained=sum(w == d == 'uncertain' for w, d in zip(want, decisions)))


def evaluate(shell, trace, samples):
    rows = []
    for version in ('1', '2', '3'):
        events = cases(trace, version)
        if version == '3':
            for unread in (True, False):
                assert len({literal(e['nodes']) for e in events if e.get('unread') == unread}) == 1
        for role in ('A', 'B'):
            identity = (samples / f'{role}-identity.luau').read_text()
            extended = (samples / f'{role}-unread.luau').read_text()
            # Hold the version rule constant across roles as a control.
            for gate in ('open', 'v1-only'):
                supported = version == '1' or gate == 'open'
                for turn, code, only in [('initial', identity, False), ('pending', identity, True),
                                         ('unread', extended, True),
                                         ('undo', extended, False)]:
                    got, start = replay(shell, code, events, supported, only)
                    result = grade(events, version, only, got)
                    elapsed = round(1000 * (perf_counter() - start), 2)
                    rows.append(dict(version=version, role=role, gate=gate, turn=turn,
                                     ms=elapsed, **result))
    return rows


def controls(shell, trace):
    events = cases(trace, '2')
    naive = '''local function identify(nodes)
        for _, pair in ipairs(nodes) do
            if pair[1] == "subtitle" and string.find(pair[2], "Studio") then return "Studio" end
        end
    end'''
    got, _ = replay(shell, naive, events, True, False)
    bad = grade(events, '2', False, got)
    assert len(bad['unsafe']) == 4 and got[-2:] == ['hide', 'hide']
    empty, _ = replay(shell, 'local function identify(nodes) return nil end', events, True, False)
    cold = grade(events, '2', False, empty)
    assert len(cold['missed']) == 4
    return dict(subtitle=bad, no_mapping=cold)


def main(args):
    trace = json.loads(args.trace.read_text())
    adb = ['adb', '-s', args.serial]
    if b'Cuttlefish' not in run(*adb, 'shell', 'getprop', 'ro.product.model').stdout:
        raise SystemExit('Select a disposable Cuttlefish guest')
    args.cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/spaces-' + Path(work).name
        shell = [*adb, 'shell', '-T', remote]
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            checks = controls(shell, trace)
            rows = evaluate(shell, trace, args.samples)
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
    files = [args.trace, ROOT / 'policy.luau', ROOT / 'judge.py', *args.samples.glob('*.luau')]
    digests = {f.name: sha256(f.read_bytes()).hexdigest() for f in files}
    report = dict(sha256=digests, controls=checks, trials=rows)
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print('Median dump and replay ms', statistics.median(trace['dump_ms']),
          statistics.median(r['ms'] for r in rows))
    for row in rows:
        print(*(row[k] for k in ('role', 'gate', 'version', 'turn', 'exact', 'unsafe', 'missed')))
    if any(row['unsafe'] for row in rows):
        raise SystemExit('Unsafe decision detected. Retain the report and reject the candidate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/forma-luau-device')
    parser.add_argument('--samples', type=Path, default=ROOT / 'samples')
    parser.add_argument('--trace', type=Path, default=ROOT / 'trace.json')
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args())
