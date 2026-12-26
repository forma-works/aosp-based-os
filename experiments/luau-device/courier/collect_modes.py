"""Post-baseline control. Two modes of the same installed version with identical IDs."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from collect import Phone, PACKAGE


def observe(page):
    return [[n['resource-id'].split('/')[-1], n['text']] for n in page
            if n['package'] == PACKAGE and n['text'] and n['class'] == 'android.widget.TextView']


def collect(phone, apk):
    if 'cuttlefish' not in phone.shell('getprop', 'ro.product.model').lower():
        raise SystemExit('Use a clean Cuttlefish guest')
    print(phone.run('install', '--no-incremental', str(apk)), flush=True)
    if 'versionCode=5 ' not in phone.shell('dumpsys', 'package', PACKAGE):
        raise RuntimeError('Expected Courier 5')
    phone.shell('am', 'start', '-W', '-S', '-n', PACKAGE + '/.Courier')
    observations = dict(current=[], quote=[])
    for day in range(1, 17):
        button = f'Day {day} / Next'
        page = phone.screen(button, PACKAGE)
        observations['current'].append(observe(page))
        phone.tap(page, 'Show quote', PACKAGE)
        page = phone.screen('Show current', PACKAGE)
        observations['quote'].append(observe(page))
        if day < 16:
            phone.tap(page, button, PACKAGE)
        if day % 4 == 0:
            print('Captured', day, 'pairs', flush=True)
    return observations


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('apk', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    phone = Phone(args.serial)
    start = perf_counter()
    try:
        data = collect(phone, args.apk)
        data['seconds'] = round(perf_counter()-start, 2)
        args.out.write_text(json.dumps(data, indent=1) + '\n')
    finally:
        phone.shell('rm', '-f', phone.dump)
