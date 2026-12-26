"""Independent OS check. Only collect aggregate counts for the synthetic app."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'spaces'))
from capture import Phone

APP = 'example.twins'


def count(phone):
    # The release-specific dump is a lab observation. No event IDs are exported.
    return int(phone.shell("dumpsys usagestats | grep 'type=LOCUS_ID_SET package=example.twins ' | wc -l"))


def observe(phone, label):
    page = phone.screen(label, APP)
    values = [n['text'] for n in page if n['package'] == APP and n['text'].startswith('Unread: ')]
    if len(values) != 1:
        raise ValueError('Missing count')
    return page, int(values[0].split()[-1])


def capture(serial, apk):
    phone = Phone(serial)
    if 'Cuttlefish' not in phone.shell('getprop','ro.product.model'):
        raise SystemExit('Only for a disposable Cuttlefish guest')
    if 'package:'+APP in phone.shell('pm','list','packages',APP).splitlines():
        raise SystemExit('Use a clean test guest')
    if 'Success' not in phone.run('install','--no-incremental',str(apk)):
        raise RuntimeError('Install failed')
    try:
        phone.shell('am','start','-S','-W','-n',APP+'/.Twins')
        observations = []
        for trial in range(4):
            page, old = observe(phone, 'Open chat')
            base = count(phone)
            start = time.monotonic()
            phone.tap(page, 'Open chat', APP)
            _, early = observe(phone, 'Return')
            first = count(phone)
            elapsed = time.monotonic()-start
            if elapsed >= 4:
                raise RuntimeError('Missed pending interval')
            time.sleep(4.5-elapsed)
            page, late = observe(phone, 'Return')
            last = count(phone)
            observations.append(dict(counts=[old,early,late], events=[base,first,last],
                                     earlyMs=round(1000*elapsed), lateMs=round(1000*(time.monotonic()-start))))
            print(trial, observations[-1], flush=True)
            if trial < 3:
                phone.tap(page, 'Return', APP)
        return observations
    finally:
        phone.shell('rm','-f',phone.dump)
        print(phone.run('uninstall', APP))


def verify(rows):
    assert __debug__ and len(rows) == 4
    for row, expected in zip(rows, [[6,6,6], [6,6,2], [6,9,9], [6,9,2]]):
        assert row['counts'] == expected
        before, during, after = row['events']
        assert row['earlyMs'] < 4000 < row['lateMs']
        assert before + 1 == during == after
    print('Four announcements by first observation. No extra announcement at refresh.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial')
    parser.add_argument('--apk', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.serial:
        if not args.apk or not args.out:
            parser.error('Supply --apk and --out for a new run')
        result = capture(args.serial, args.apk)
        with args.out.open('x') as out:
            json.dump(result, out, indent=2)
            out.write('\n')
        verify(result)
    else:
        verify(json.loads((ROOT/'trace/locus.json').read_text()))
