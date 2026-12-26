"""Walk normal controls on two separately installed Courier builds. Only synthetic screens."""
import argparse
import json
from pathlib import Path
import re
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'courier'))
from collect import Phone, PACKAGE


def observe(phone, label):
    page = phone.screen(label, PACKAGE)
    # Reuse the XML from this exact snapshot. Opaque integers mean same immediate parent.
    xml = ET.fromstring(phone.shell('cat', phone.dump))
    parents = {child: parent for parent in xml.iter() for child in parent}
    groups = {}
    rows = []
    for node in xml.iter('node'):
        if (node.get('package') == PACKAGE and node.get('text') and
                node.get('class') == 'android.widget.TextView'):
            group = groups.setdefault(parents[node], len(groups)+1)
            rows.append([node.get('resource-id').split('/')[-1], node.get('text'), group])
    if len(rows) < 11 or rows[0][1] != 'Design' or rows[-1][0] != 'body':
        raise ValueError(f'Incomplete screen {rows}')
    return page, rows


def collect(phone, apks, version):
    print(phone.run('install', '--no-incremental', '-r', str(apks/f'{version}.apk')), flush=True)
    metadata = phone.shell('dumpsys', 'package', PACKAGE)
    if not re.search(fr'\bversionCode={version}\b', metadata):
        raise RuntimeError('Stale Courier build')
    phone.shell('am', 'start', '-S', '-W', '-n', PACKAGE + '/.Courier')
    count = 8 if version == 6 else 10
    screens = []
    for index in range(count):
        next_button = f'Next / {index+1}'
        page, rows = observe(phone, next_button)
        record = {'open': rows}
        if version == 6:
            actions = [n['text'] for n in page if n['package'] == PACKAGE and
                       n['class'] == 'android.widget.Button' and n['text'] not in (next_button, 'Reset')]
            if len(set(actions)) != 5:
                raise RuntimeError(f'Unexpected menu {actions}')
            for action in actions:
                phone.tap(page, action, PACKAGE)
                page, record[action] = observe(phone, next_button)
        screens.append(record)
        print(version, index+1, len(record), 'screens', flush=True)
        if index+1 < count:
            phone.tap(page, next_button, PACKAGE)
    return screens


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('apks', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    phone = Phone(args.serial)
    if 'cuttlefish' not in phone.shell('getprop', 'ro.product.model').lower():
        raise SystemExit('Only for a disposable Cuttlefish guest')
    if 'package:' + PACKAGE in phone.shell('pm', 'list', 'packages', PACKAGE).splitlines():
        raise SystemExit('Use a clean test guest without Courier')
    args.out.mkdir(parents=True, exist_ok=False)
    times = dict(build=phone.shell('getprop', 'ro.build.fingerprint'), dumps=phone.times)
    try:
        for version in (6, 7):
            start = time.monotonic()
            rows = collect(phone, args.apks, version)
            times[version] = round(time.monotonic()-start, 2)
            (args.out/f'v{version}.json').write_text('\n'.join(
                [json.dumps(rows, separators=(',', ':')),'']))
            (args.out/'times.json').write_text(json.dumps(times, indent=2)+'\n')
    finally:
        phone.shell('rm', '-f', phone.dump)
