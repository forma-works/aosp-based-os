"""One fixed budget per candidate. Record first responses, never repair against tests."""
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
APIS = {
    'setText': 'Register ui.onDraw(function(s) ... end). Inside it use ui.setText(key, text) to write. Skip a write to preserve a value. Direct writes at setup last only one frame.',
    'bind': 'Register ui.bind(key, function(s) ... end). Return replacement text or nil to preserve.',
    'transform': 'Register ui.transform(key, function(value, s) ... end). value is the current text including earlier layers. Return transformed text or nil to preserve.',
}
COMMON = '''Write short standalone Luau scripts for a two-label messaging app. Use only this API.
Register at top level. Draw handlers run on every event, in layer order, starting with fresh app text.
Keys are "title" and "detail". s.title and s.detail are original strings. s.n is unread count,
s.group, s.star, s.sharing are booleans. ui.read(key) during draw returns the current composed text,
including prior layers. Changes to existing text must preserve unrelated decorations by other scripts.
Use exactly the quoted wording. Leave other labels alone. No top-level return, markdown, comments,
files or tools. Answer with a single JSON object mapping every request ID to complete Luau source as a string.
Each ID is independent. For later turns revise its previous script while keeping all unsuperseded requirements.'''

SINGLES = [
    'Replace title with "Inbox".', 'Replace detail with "Quiet".',
    'Append " (N)" to the title, N is the unread count, even zero.',
    'Prefix the title with "* " if starred.', 'Uppercase the title.',
    'Append "!" to detail for groups only.', 'Prefix detail with "N: " using unread count.',
    'Replace title with "Private" while sharing.', 'Replace detail with "Busy" above 10 unread.',
    'Replace detail with "Read" for zero, otherwise "Unread".',
    'Append " +" to starred titles with unread messages.', 'Wrap title in square brackets.',
    'Append " / group" to group titles.', 'Replace detail with original title.',
    'Replace both labels with "Hidden" while sharing.',
    'Append "?" to detail unless starred.', 'Prefix title with "DM " for direct chats.',
    'Replace detail with "1 message" for one, otherwise "N messages".',
    'Append " [many]" to title at 50 or more unread.', 'Lowercase detail.',
]
CHAINS = [
    ['Append " (N)" to title using unread count, even zero.', 'Only for groups.', 'Also skip zero.'],
    ['Prefix starred titles with "* ".', 'Also append "!" to group details.', 'Remove the star prefix only.'],
    ['Replace detail with "Busy" above 10 unread.', 'Make the threshold 50 instead.', 'Include 50 itself too.'],
    ['Append "?" to the title.', 'Move that suffix to detail instead.', 'Suppress the suffix while sharing.'],
    ['Uppercase title.', 'While sharing replace title with "Private" instead.', 'While sharing also replace detail with "Hidden".'],
]


def generate(api, directory):
    previous = {}
    for batch in ['solo', 0, 1, 2]:
        path = directory / f'{api}-{batch}.json'
        if path.exists():
            previous = json.loads(path.read_text())
            continue
        tasks = ({str(i): text for i, text in enumerate(SINGLES)} if batch == 'solo' else
                 {str(i): dict(requests=chain[:batch+1], prior=previous[str(i)] if batch else '')
                  for i, chain in enumerate(CHAINS)})
        prompt = chr(10).join([COMMON, APIS[api], json.dumps(tasks)])
        with tempfile.TemporaryDirectory() as work:
            reply = Path(work) / 'answer'
            subprocess.run(['codex', 'exec', '--ephemeral', '--skip-git-repo-check', '--sandbox',
                            'read-only', '-o', reply, '--', prompt], cwd=work, check=True,
                           stdin=subprocess.DEVNULL, timeout=180)
            result = json.loads(reply.read_text().strip().removeprefix('```json').removesuffix('```'))
        if result.keys() != tasks.keys() or not all(isinstance(s, str) for s in result.values()):
            raise ValueError('Incomplete batch')
        path.write_text(json.dumps(result, indent=2) + chr(10))
        previous = result
        print(api, batch, 'recorded', flush=True)


if __name__ == '__main__':
    import sys
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    for name in APIS:
        generate(name, dest)
