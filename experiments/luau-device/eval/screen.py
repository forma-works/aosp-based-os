"""Pixel replay for one composed pair. Generated source never runs in the UI-enabled host."""
import json
from io import BytesIO
from time import sleep, monotonic
import shlex
from PIL import Image, ImageChops
from guest import deploy, run
from cases import EVENTS, expected
from author import APIS


def check(args, adb, shell, work, remote, report, evaluate):
    states = [EVENTS[i] for i in [0, 1, 2, 3, 10, 11, 12, 13, 14]]
    ids = [2, 3]
    traces = {}
    for api in APIS:
        cases = json.loads((args.samples / f'{api}-solo.json').read_text())
        traces[api] = evaluate(shell, api, [cases[str(i)] for i in ids], states)
    deploy(args.cache.resolve(), work, adb, remote, screen=True)
    run(*adb, 'shell', 'input keyevent WAKEUP; wm dismiss-keyguard')

    def frame():
        image = Image.open(BytesIO(run(*adb, 'exec-out', 'screencap', '-p').stdout)).convert('RGB')
        w, h = image.size
        return image.crop((0, h // 8, w, h * 7 // 8))

    def draw(labels):
        for k, v in zip(['title', 'detail'], labels):
            cmd = ['am', 'start', '-W', '-n', 'works.forma.fixture/.Board',
                   '--es', 'region', k, '--es', 'text', v]
            run(*adb, 'shell', shlex.join(cmd))

    refs = {}
    for state in states:
        for labels in [(state['title'], state['detail']), expected(ids, state)]:
            if labels not in refs:
                draw(labels)
                sleep(0.6)
                refs[labels] = frame()
    if len({v.tobytes() for v in refs.values()}) != len(refs):
        raise RuntimeError('Indistinguishable reference screens')

    def matches(ref):
        deadline = monotonic() + 2
        while monotonic() < deadline:
            if not ImageChops.difference(frame(), ref).getbbox():
                return True
        return False

    for api, trace in traces.items():
        checks = []
        for i, (state, got) in enumerate(zip(states, trace)):
            original = state['title'], state['detail']
            draw(original)
            if not matches(refs[original]):
                raise RuntimeError('Host redraw failed')
            if state['allow']:
                # Only send bounded data into the fixed renderer.
                code = ''.join(f'ui.setText("{k}", {json.dumps(v)}); '
                               for k, v in zip(['title', 'detail'], got)) + 'return "sent"'
                run(*shell, data=code.encode(), timeout=5)
            checks.append(matches(refs[expected(ids, state)]))
            if i == 5:
                frame().save(args.out / f'{api}.png')
        report[api]['screen'] = checks
        print(api, 'pixels', sum(checks), '/', len(checks), flush=True)
