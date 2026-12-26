"""Collect paired UI snapshots from a disposable, synthetic Cuttlefish guest."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET

PKG = 'example.twospaces'


class Phone:
    def __init__(self, serial):
        self.adb = ['adb', '-s', serial]
        self.dump = '/data/local/tmp/spaces-' + uuid.uuid4().hex + '.xml'
        self.times = []

    def run(self, *args):
        return subprocess.check_output([*self.adb, *args], timeout=30, text=True).strip()

    def shell(self, *args):
        return self.run('shell', '-T', *args)

    def screen(self, label=None, package=PKG):
        for _ in range(4):
            time.sleep(.28)
            start = time.monotonic()
            # Never reuse an earlier dump when Android fails to produce one.
            xml = self.shell(f'rm -f {self.dump}; uiautomator dump {self.dump} >/dev/null; '
                             f'if test -s {self.dump}; then cat {self.dump}; fi')
            self.times.append(round((time.monotonic() - start) * 1000))
            if not xml:
                continue
            nodes = [n.attrib for n in ET.fromstring(xml).iter('node')]
            if label is None or any(n['text'] == label and n['package'] == package for n in nodes):
                return nodes
        raise RuntimeError(f'Missing screen or control {label!r} in {package}')

    def tap(self, nodes, text, package=PKG):
        hits = [n for n in nodes if n['package'] == package and n['text'] == text]
        if len(hits) != 1:
            raise RuntimeError(f'Expected exactly one {text!r}, got {len(hits)}')
        x, y, right, bottom = map(int, re.findall(r'-?\d+', hits[0]['bounds']))
        self.shell('input', 'tap', str((x + right) // 2), str((y + bottom) // 2))


def observe(nodes):
    # Only the synthetic package's visible text controls cross this boundary.
    # No navigation history, activity names, notification contents or info page.
    return [[n['resource-id'].split('/')[-1], n['text']] for n in nodes
            if n['package'] == PKG and n['text'] and n['class'] == 'android.widget.TextView']


def collect(phone, version, apks):
    result = []
    # Only POST_NOTIFICATIONS is requested. No listener or accessibility service.
    print(phone.run('install', '-r', '-g', str(apks / f'{version}.apk')), flush=True)
    metadata = phone.shell('dumpsys', 'package', PKG)
    assert re.search(fr'\bversionCode={version}\b', metadata)
    phone.shell('am', 'start', '-W', '-n', PKG + '/.Inbox')
    inbox = phone.screen('Design / Studio')
    result.append(dict(route='inbox', nodes=observe(inbox)))

    for path in ('list', 'notification'):
        for space in ('Studio', 'Family'):
            title = 'Design / ' + space
            if path == 'list':
                phone.tap(inbox, title)
            else:
                phone.shell('cmd', 'statusbar', 'expand-notifications')
                shade = phone.screen(title, 'com.android.systemui')
                # A collapsed group exposes both titles, but tapping one only expands it.
                if any(n['resource-id'] == 'android:id/expand_button_number' and n['text'] == '2'
                       for n in shade) and any(n['content-desc'] == 'Expand' and
                                                n['resource-id'] == 'android:id/expand_button'
                                                for n in shade):
                    phone.tap(shade, '2', 'com.android.systemui')
                    shade = phone.screen(title, 'com.android.systemui')
                phone.tap(shade, title, 'com.android.systemui')
            chat = phone.screen('Mark read')
            for unread in (True, False):
                if not unread:
                    phone.tap(chat, 'Mark read')
                    chat = phone.screen('Mark unread')
                result.append(dict(route=path, work=space == 'Studio', unread=unread,
                                   nodes=observe(chat)))
            # The judge confirms the destination independently *after* observing it.
            phone.tap(chat, 'Group info')
            phone.screen('Account / ' + space)
            phone.shell('am', 'start', '-W', '--activity-clear-top', '-n', PKG + '/.Inbox')
            inbox = phone.screen('Design / Studio')
            print(version, path, space, 'verified', flush=True)
    phone.shell('input', 'keyevent', 'HOME')
    home = phone.screen()
    if any(n['package'] == PKG for n in home):
        raise RuntimeError('Still in app')
    result.append(dict(route='home', nodes=[]))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--apks', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--topicless', action='store_true', help='Only capture the separate V4 control')
    args = parser.parse_args()
    phone = Phone(args.serial)
    model = phone.shell('getprop', 'ro.product.model')
    if 'cuttlefish' not in model.lower() or phone.shell('getprop', 'sys.boot_completed') != '1':
        raise SystemExit('Only for a booted, disposable Cuttlefish guest')
    if 'package:' + PKG in phone.shell('pm', 'list', 'packages', PKG).splitlines():
        raise SystemExit('Already installed. Use a fresh guest or remove your old test package.')
    report = dict(build=phone.shell('getprop', 'ro.build.fingerprint'), versions={},
                  dump_ms=phone.times)
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    try:
        for version in ((4,) if args.topicless else (1, 2, 3)):
            report['versions'][version] = collect(phone, version, args.apks)
            report['capture_seconds'] = round(time.monotonic() - start, 2)
            (args.out / 'trace.json').write_text(json.dumps(report, indent=2) + '\n')
    finally:
        phone.shell('rm', '-f', phone.dump)
