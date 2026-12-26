"""Walk the public archive UI. Only ordered TextView pairs reach the readers."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'spaces'))
from capture import Phone

PACKAGE = 'example.courier'


def collect(phone, apks, version):
    print(phone.run('install', '--no-incremental', '-r', str(apks / f'{version}.apk')), flush=True)
    metadata = phone.shell('dumpsys', 'package', PACKAGE)
    if not re.search(fr'\bversionCode={version}\b', metadata):
        raise RuntimeError('Stale APK')
    phone.shell('am', 'start', '-W', '-S', '-n', PACKAGE + '/.Courier')
    screens = []
    for day in range(1, 17):
        button = f'Day {day} / Next'
        page = phone.screen(button, PACKAGE)
        rows = [[n['resource-id'].split('/')[-1], n['text']] for n in page
                if n['package'] == PACKAGE and n['text'] and n['class'] == 'android.widget.TextView']
        if not rows or rows[0][1] != 'Design' or rows[-1][0] != 'body':
            raise RuntimeError(f'Incomplete screen {version}/{day}')
        screens.append(rows)
        if day < 16:
            phone.tap(page, button, PACKAGE)
    return screens


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--apks', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    phone = Phone(args.serial)
    if 'cuttlefish' not in phone.shell('getprop', 'ro.product.model').lower():
        raise SystemExit('Use a disposable Cuttlefish guest')
    if 'package:' + PACKAGE in phone.shell('pm', 'list', 'packages', PACKAGE).splitlines():
        raise SystemExit('Use a clean guest without an earlier install of Courier')
    args.out.mkdir(exist_ok=False)
    report = dict(build=phone.shell('getprop', 'ro.build.fingerprint'), dumps=phone.times, seconds={})
    try:
        for version in (1, 2, 3, 4):
            start = time.monotonic()
            rows = collect(phone, args.apks, version)
            report['seconds'][version] = round(time.monotonic()-start, 2)
            (args.out / f'v{version}.json').write_text(json.dumps(rows, indent=1) + '\n')
            (args.out / 'times.json').write_text(json.dumps(report, indent=2) + '\n')
            print(version, len(rows), report['seconds'][version], flush=True)
    finally:
        phone.shell('rm', '-f', phone.dump)
