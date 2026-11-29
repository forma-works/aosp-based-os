# Project context

- At the start of each new project task, read `~/project-notes/Project.txt` and consult any other files in `~/project-notes/` relevant to the task. Reread the relevant notes if the user says they changed.
- Use `~/project-notes/` for shared project context and decisions. For current build status, check the live VM logs and tmux sessions. Treat dated checkpoints as historical.

## Agent setup in an AOSP checkout

- From the AOSP root, run `device/aosp_os/cuttlefish/install-workspace-notes.sh "$PWD"` to install the root `AGENTS.md` and shared project notes. The installer includes the HTML concept notes. If it reports a conflict, merge the existing edits before retrying.
- Running `scripts/aosp-tools.sh` without arguments also installs Codex CLI. The README uses `--cuttlefish-only` for Android build hosts that only need Cuttlefish.
