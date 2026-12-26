# Project context

- At the start of each new project task, read `docs/project.md` in the product repo (available on the VM as `~/project-notes/project.md`) and consult any other files in `~/project-notes/` relevant to the task. Reread the relevant notes if the user says they changed.
- Use `~/project-notes/` for shared project context and decisions. For current build status, check the live VM logs and tmux sessions. Treat dated checkpoints as historical.

## Developing Luau operations

- Follow [the capability development loop](docs/self-improvement.md) when working on Luau operations. Reproduce the gap with a script, try composing existing operations and replay earlier user decisions after the change. Test broadly on Android. Refer runtime, permission and sandbox changes for separate review.

## Artifact API documentation

- When changing the APIs exposed to Luau scripts, update the visual reference in `docs/luau.md` (published publicly from main) as part of the same work. Cover UI components, events, state, actions, and Android capabilities.
- Lead with a diagram or on-device example. For each API, show what a script can receive, return, or request, where it works, and what permissions or limits apply. Use shipped defaults as examples when they demonstrate how APIs compose. Label proposals and record what has been verified on Cuttlefish.

## Agent setup in an AOSP checkout

- If you want Codex to pick up project context from the AOSP workspace, run `~/aosp-based-os/install-workspace-notes.sh ~/aosp` after source sync. This uses the OS repository clone already created for host setup and links to its canonical files. If it reports a conflict, merge the existing edits before retrying.
- Running `scripts/aosp-tools.sh` without arguments also installs Codex CLI. The README uses `--cuttlefish-only` for Android build hosts that only need Cuttlefish.
