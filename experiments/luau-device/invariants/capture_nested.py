"""Install the unseen layout update. No extra privileges for the synthetic app."""
import argparse
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET

from capture_panels import PACKAGE, Phone, observe


def regions(phone, rows):
    root = ET.fromstring(phone.shell('cat', phone.dump))
    parent = {child: node for node in root.iter() for child in node}
    views = [n for n in root.iter('node') if n.get('package') == PACKAGE and n.get('text')
             and n.get('class') == 'android.widget.TextView']
    # The first text view is the page title in this fixture. Give each direct
    # child container of its parent a local number, excluding the page itself.
    page = parent[views[0]]
    groups = {page: 1}
    out = []
    for node in views:
        top = parent[node]
        while top != page and parent[top] != page:
            top = parent[top]
        out.append(groups.setdefault(top, len(groups)+1))
    assert len(out) == len(rows)
    return out


def collect(phone, apks):
    if 'cuttlefish' not in phone.shell('getprop', 'ro.product.model').lower():
        raise SystemExit('Only for a disposable Cuttlefish guest')
    meta = phone.shell('dumpsys','package',PACKAGE)
    assert re.search(r'\bversionCode=7\b', meta), 'Install Courier 7 from the same build first'
    print(phone.run('install','--no-incremental','-r',str(apks/'8.apk')), flush=True)
    assert re.search(r'\bversionCode=8\b', phone.shell('dumpsys','package',PACKAGE))
    phone.shell('am','start','-S','-W','-n',PACKAGE+'/.Courier')
    screens = []
    for i in range(10):
        button = f'Next / {i+1}'
        page, rows = observe(phone, button)
        screens.append(dict(rows=rows, regions=regions(phone, rows)))
        if i < 9:
            phone.tap(page, button, PACKAGE)
    return screens


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('apks', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    phone = Phone(args.serial)
    start = time.monotonic()
    try:
        screens = collect(phone, args.apks)
        with args.out.open('x') as out:
            json.dump(dict(screens=screens, seconds=round(time.monotonic()-start, 2)), out)
            out.write('\n')
    finally:
        phone.shell('rm','-f',phone.dump)
