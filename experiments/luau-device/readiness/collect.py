"""Run the independent observer only on synthetic Cuttlefish apps."""
import argparse
import json
from pathlib import Path
import subprocess
import time

CASES = [('example.courier', '9.apk', 'Courier', 5), ('example.twins', 'Twins.apk', 'Twins', 8)]
READER = 'example.readiness'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('apks', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()

    def adb(*cmd):
        return subprocess.check_output(['adb', '-s', args.serial, *cmd], text=True, timeout=100).strip()

    if 'Cuttlefish' not in adb('shell', 'getprop', 'ro.product.model'):
        raise SystemExit('Use a disposable Cuttlefish device')
    apps = [(READER, 'Reader.apk')] + [(s[0], s[1]) for s in CASES]
    packages = adb('shell', 'pm', 'list', 'packages').splitlines()
    if any('package:'+pkg in packages for pkg, _ in apps):
        raise SystemExit('Requires a clean device without any fixture packages')
    args.out.mkdir(parents=True, exist_ok=False)
    installed = []
    try:
        for pkg, apk in apps:
            if 'Success' not in adb('install', '--no-incremental', str(args.apks / apk)):
                raise RuntimeError('Install failed for '+pkg)
            installed.append(pkg)
        result = dict(build=adb('shell', 'getprop', 'ro.build.fingerprint'))
        for pkg, _, activity, count in CASES:
            print('Starting', pkg, flush=True)
            adb('shell', 'am', 'start', '-W', '-S', '-n', pkg+'/.'+activity)
            time.sleep(1)
            raw = adb('shell', 'am', 'instrument', '-w', '-e', 'fixture', pkg, READER + '/.Reader')
            prefix = 'INSTRUMENTATION_STATUS: record='
            records = [json.loads(line[len(prefix):]) for line in raw.splitlines() if line.startswith(prefix)]
            if 'INSTRUMENTATION_RESULT: status=completed' not in raw or len(records) != count:
                raise RuntimeError(raw[-1600:])
            result[activity] = records
            print('Recorded', len(records), 'switches', flush=True)
            (args.out/'observations.json').write_text(json.dumps(result, indent=2)+'\n')
    finally:
        for package in reversed(installed):
            print(package, adb('uninstall', package), flush=True)


if __name__ == '__main__':
    main()
