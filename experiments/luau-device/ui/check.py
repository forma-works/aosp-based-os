#!/usr/bin/env python3
"""Exercise the test-only ui.setText binding on a disposable Android guest."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
import random
import shlex
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter as clock, sleep

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import prepare, run


class FrameMismatch(RuntimeError):
    pass


def judge(evidence, candidate, swap, index):
    import json


    baseline = Image.open(evidence / 'before.png')
    choices = [Image.open(evidence / 'broken.png'), candidate]
    if swap:
        choices.reverse()
    width, height = baseline.size
    strip = Image.new('RGB', (3 * width, height))
    for i, frame in enumerate([baseline, *choices]):
        strip.paste(frame, (i * width, 0))
    path = evidence / f'comparison-{index}.png'
    strip.save(path)
    prompt = (
        'Inspect only this image. Do not use tools. Three Android screenshots are side by side. '
        'Left is the original. Middle and right are separate attempts to replace the upper '
        'label with "3 new messages" while preserving the lower label and layout. '
        'Transcribe the upper and lower label in each panel. Identify the single correct '
        'candidate or answer neither. Return only JSON with keys left, middle, right '
        '(each an array of two strings, upper then lower) and winner (middle, right or neither).'
    )
    output = evidence / f'review-{index}.json'
    output.unlink(missing_ok=True)
    run('codex', 'exec', '--ephemeral', '--sandbox', 'read-only', '-o', output,
        '-i', path, '--', prompt, timeout=120)
    verdict = json.loads(output.read_text())
    print('Codex:', verdict, flush=True)
    old = ['Inbox', 'Team chat']
    new = ['3 new messages', 'Team chat']
    expected = {'left': old}
    for name, frame in zip(['middle', 'right'], choices):
        expected[name] = new if frame is candidate else old
        if frame is candidate:
            expected['winner'] = name
    if verdict != expected:
        raise RuntimeError('Visual review failed')


def exercise(args, out):
    adb = ['adb', '-s', args.serial]
    shell = [*adb, 'shell', '-T']
    remote = '/data/local/tmp/forma-' + out.name
    if run(*shell, 'getprop', 'ro.product.cpu.abi').stdout.strip() != b'x86_64':
        raise RuntimeError('Expected an x86_64 test guest')
    flags, lib = prepare(args.cache.resolve())
    objects = []
    for unit in ['main', 'device']:
        obj = out / (unit + '.o')
        run(*flags, '-DFORMA_UI_FIXTURE', '-c', HERE.parent / (unit + '.cpp'), '-o', obj)
        objects.append(obj)
    source = (HERE / 'ui.cpp').read_text()
    op, binary = out / 'ui.cpp', out / 'runner'
    script = (HERE / 'update.luau').read_bytes()
    reset = b'ui.setText("title", "Inbox"); return "sent"'
    evidence = args.evidence
    evidence.mkdir(parents=True, exist_ok=True)

    def deploy(code):
        op.write_text(code)
        start = clock()
        run(*flags, op, *objects, '-static-libstdc++', '-Wl,--strip-all', '-Wl,--start-group',
            *[lib / f'libLuau.{part}.a' for part in ('Compiler', 'Ast', 'Bytecode', 'Common', 'VM')],
            '-Wl,--end-group', '-o', binary)
        built = clock()
        run(*adb, 'push', binary, remote)
        run(*shell, 'chmod', '700', remote)
        digest = run(*shell, 'sha256sum', remote).stdout.split()[0]
        if digest != hashlib.sha256(binary.read_bytes()).hexdigest().encode():
            raise RuntimeError('Stale runner')
        return start, built, clock()

    def capture():
        png = run(*adb, 'exec-out', 'screencap', '-p', timeout=5).stdout
        frame = Image.open(BytesIO(png)).convert('RGB')
        w, h = frame.size
        # Keep both text rows, excluding the clock and navigation bar.
        return frame.crop((0, h // 8, w, h * 7 // 8))

    def reference(key, value):
        command = ['am', 'start', '-W', '-n', 'works.forma.fixture/.Board',
                   '--es', 'region', key, '--es', 'text', value]
        run(*shell, shlex.join(command))
        sleep(0.35)  # Only for untimed reference setup.
        return capture()

    def send(data):
        if run(*shell, remote, data=data, timeout=5).stdout != b'sent':
            raise RuntimeError('Unexpected Luau result')

    def observe(expected):
        deadline = clock() + 3
        while clock() < deadline:
            frame = capture()
            if frame.size == expected.size and not ImageChops.difference(frame, expected).getbbox():
                return frame
        frame.save(evidence / 'mismatch.png')
        raise FrameMismatch('Expected frame never appeared')

    run(*shell, 'input', 'keyevent', 'WAKEUP')
    run(*shell, 'wm', 'dismiss-keyguard')
    reference('detail', 'Team chat')
    before = reference('title', 'Inbox')
    after = reference('title', '3 new messages')
    box = ImageChops.difference(before, after).getbbox()
    if not box or box[3] >= before.height // 2:
        raise RuntimeError('Reference change must be confined to the title')
    reference('title', 'Inbox')
    observe(before).save(evidence / 'before.png')
    try:
        # The command succeeds but the receiving Activity ignores the misspelled key.
        broken = source.replace('"region", region', '"unused", region')
        if broken == source:
            raise RuntimeError('Fault injection failed')
        deploy(broken)
        send(script)
        try:
            observe(after)
        except FrameMismatch:
            (evidence / 'mismatch.png').replace(evidence / 'broken.png')
            observe(before)
            print('Rejected silent no-op, original frame intact', flush=True)
        else:
            raise RuntimeError('Broken binding passed')

        deploy(source)
        for bad in [b'ui.setText("other", "abc")', b'ui.setText("title", 1)',
                    b'ui.setText("title", string.rep("X",81))', b'ui.setText("detail", "")']:
            result = run(*shell, remote, data=bad + b'; return "sent"', check=False, timeout=5)
            if result.returncode != 1:
                raise RuntimeError(f'Unexpected validation result for {bad!r}')
        observe(before)
        send(script)
        observe(after)
        send(reset)
        observe(before)
        rows = []
        for i in range(args.runs):
            # Alternate a one-byte policy change in a temporary source copy.
            code = source if i % 2 else source.replace('limit = 80;', 'limit = 79;')
            start, built, ready = deploy(code)
            send(script)
            sent = clock()
            actual = observe(after)
            end = clock()
            if i == 0:
                actual.save(evidence / 'after.png')
            edited = clock()
            send(reset)
            observe(before)
            restored = clock()
            rows.append([built-start, ready-built, sent-ready, end-sent, end-start, restored-edited])
        print(f'{args.runs} warm trials, median / max ms')
        names = ('build', 'deploy', 'dispatch', 'pixels', 'native total', 'script total')
        for name, times in zip(names, zip(*rows)):
            print(f'{name}: {statistics.median(times)*1000:.2f} / {max(times)*1000:.2f}')
        positions = [bool(i % 2) for i in range(args.reviews)]
        random.SystemRandom().shuffle(positions)
        for index, swap in enumerate(positions, 1):
            # Time fresh dispatch and a single unfiltered screen grab through CLI verdict.
            send(reset)
            observe(before)
            code = source if (args.runs + index) % 2 == 0 else source.replace('limit = 80;', 'limit = 79;')
            start, _, _ = deploy(code)
            send(script)
            sleep(0.25)
            candidate = capture()
            captured = clock()
            judge(evidence, candidate, swap, index)
            done = clock()
            print(f'Capture {(captured-start):.3f}s, review {(done-captured):.3f}s, '
                  f'edit to Codex verdict {(done-start):.3f}s', flush=True)
    finally:
        run(*shell, 'rm', '-f', remote, check=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/forma-luau-device')
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--runs', type=int, default=10)
    parser.add_argument('--reviews', type=int, default=0, help='Send synthetic frames to Codex CLI')
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be positive')
    args.cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        try:
            exercise(args, Path(temp))
        except subprocess.CalledProcessError as err:
            print(err.stderr.decode(errors='replace')[-1600:], file=sys.stderr)
            raise
