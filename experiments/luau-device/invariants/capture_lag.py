"""Capture before, during and after delayed rebinding in Courier 9."""
import argparse
import json
from pathlib import Path
import re
import time

from capture_nested import PACKAGE, Phone, observe, regions


def screen(phone, item):
    page, rows = observe(phone, f'Next / {item}')
    return page, [[k, text, group] for (k, text, _), group in zip(rows, regions(phone, rows))]


def collect(phone, apks):
    if 'cuttlefish' not in phone.shell('getprop', 'ro.product.model').lower():
        raise SystemExit('Only for a disposable Cuttlefish guest')
    if 'package:' + PACKAGE in phone.shell('pm','list','packages',PACKAGE).splitlines():
        raise SystemExit('Requires a clean guest without Courier')
    print(phone.run('install','--no-incremental',str(apks/'9.apk')), flush=True)
    assert re.search(r'\bversionCode=9\b', phone.shell('dumpsys','package',PACKAGE))
    phone.shell('am','start','-S','-W','-n',PACKAGE+'/.Courier')
    screens = []
    for i in range(1, 11, 2):
        page, before = screen(phone, i)
        start = time.monotonic()
        phone.tap(page, f'Next / {i}', PACKAGE)
        _, during = screen(phone, i+1)
        elapsed = time.monotonic() - start
        if elapsed >= 5.5 or before != during:
            raise RuntimeError(f'Missed the stale window at {i}, {elapsed:.3f}s')
        # Only the evaluator knows this artificial delay. Never pass it to the reader.
        time.sleep(6.1 - elapsed)
        page, after = screen(phone, i+1)
        if after == during:
            raise RuntimeError(f'No refresh at {i}')
        screens.append(dict(before=before, during=during, after=after,
                            elapsed=round(elapsed, 3), settled=round(time.monotonic()-start, 3)))
        print(i, 'captured', round(elapsed, 2), flush=True)
        if i < 9:
            phone.tap(page, f'Next / {i+1}', PACKAGE)
    return screens


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('apks', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    phone = Phone(args.serial)
    try:
        screens = collect(phone, args.apks)
        with args.out.open('x') as out:
            json.dump(screens, out)
            out.write('\n')
    finally:
        phone.shell('rm','-f',phone.dump)
