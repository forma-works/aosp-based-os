"""Build the existing read-only Luau runner, optionally with the trusted UI fixture."""
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from verify import prepare, run


def deploy(cache, out, adb, remote, screen=False):
    flags, lib = prepare(cache)
    binary = out / 'runner'
    if screen:
        flags.extend(['-DFORMA_UI_FIXTURE', ROOT / 'ui/ui.cpp'])
    run(*flags, ROOT / 'main.cpp', ROOT / 'device.cpp', '-static-libstdc++',
        '-Wl,--strip-all', '-Wl,--start-group',
        *[lib / f'libLuau.{part}.a' for part in ('Compiler', 'Ast', 'Bytecode', 'Common', 'VM')],
        '-Wl,--end-group', '-o', binary)
    run(*adb, 'push', binary, remote)
    run(*adb, 'shell', 'chmod', '700', remote)
    digest = run(*adb, 'shell', 'sha256sum', remote).stdout.split()[0].decode()
    if digest != sha256(binary.read_bytes()).hexdigest():
        raise RuntimeError('Guest digest mismatch')
