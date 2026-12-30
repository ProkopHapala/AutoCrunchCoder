# agentterm

A small terminal for working with AI agents (`claude`, `codex`, `agy`) and plain shells, in tabs. It adds what ordinary terminals lack:

- **click a file, image or directory** the agent mentions, and it opens in your normal program
- **rest the mouse on it** and see a small preview
- **hand a part of the conversation with one agent over to another** (F5), below a prepared prompt
- **write long messages in a real editor**, with new lines, mouse, selection and undo
- **normal copy and paste**, also for images

Two Python files, about 45-50 MB of memory (each agent needs 130-260 MB more).

![Preview of an image mentioned by claude](doc/preview.png)

## Start

    ~/git/AutoCrunchCoder/agentterm/agentterm.py -C ~/git/slimgl claude              # agent in a project
    ~/git/AutoCrunchCoder/agentterm/agentterm.py -C ~/git/slimgl claude --continue   # go on with the latest conversation there
    ~/git/AutoCrunchCoder/agentterm/agentterm.py -C ~/git/slimgl codex
    ~/git/AutoCrunchCoder/agentterm/agentterm.py -C ~/git/slimgl agy
    ~/git/AutoCrunchCoder/agentterm/agentterm.py                                     # your shell, in the current directory

`-C` must come first. Everything after the directory is the command with its own options. The window closes when the program ends normally; after an error it stays open and shows the status.

To type less, add this to `~/.bashrc`; then `agt claude` starts an agent in the current directory:

    agt() { ~/git/AutoCrunchCoder/agentterm/agentterm.py "$@" & disown; }

### Launcher in the Xfce panel
Right click on the panel, Panel > Add New Items > Launcher; then in its Properties add a new empty item. Name `agentterm`, icon `utilities-terminal`, "Run in terminal" off, and as Command one of these:

    /home/prokophapala/git/AutoCrunchCoder/agentterm/agentterm.py
    bash -ic "/home/prokophapala/git/AutoCrunchCoder/agentterm/agentterm.py -C /home/prokophapala/git/slimgl claude"

The first opens a shell: `cd` to a project and start `claude`, `codex` or `agy` there. The second opens an agent in a project. Write full paths (here for the user `prokophapala`): a launcher does not understand `~`. `bash -ic` is needed for agents, because only `~/.bashrc` says where `claude` and `codex` are.

### Installation
Nothing to compile. On Ubuntu 22.04:

    sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-vte-2.91 gir1.2-gtksource-4 xdg-utils

## Menus

Everything can be done with the mouse:

| Where | What is there |
|---|---|
| menu bar | new tab, copy and paste, handing over, files, tabs |
| right click in the terminal | open the file under the mouse, copy its path, open its directory; copy, paste; hand over the answer; copy workdir, open in file manager; **terminal, claude, codex or agy in the same directory** |
| right click on a tab | the same new tabs, workdir and handing over, for that tab; close it |
| **+** | terminal, claude, codex or agy in the same directory |

An agent started from a menu runs in a shell, so the tab stays as a terminal when it ends. Shift+right click goes to the program in the terminal.

## Tabs

| Key | Result |
|---|---|
| Ctrl+Shift+T | new shell in the same directory |
| Alt+1 ... Alt+9, Ctrl+Page Up/Down | go to a tab; tabs can be dragged |
| Ctrl+Shift+W, or middle click on the tab | closes it; asks when an agent runs there |

`…` after the name: the agent is working. `●`: it finished while you were in another tab. For codex this is not shown when several of its sessions are active in one directory.

## Handing work over (F5)

The window shows the whole session of the agent in this tab, one row per message, `USER` and `AGENT claude` in turns.

1. **Select messages**: drag over them, or click the first and Shift+click the last; Ctrl+click adds single ones. Buttons: *last answer*, *last exchange* (chosen at the start), *all*.
2. **Click a prompt**. The text below shows exactly what will be handed over.
3. **Click a target**: an open tab, a new agent, or the clipboard.

The text then waits in the box of the other tab. **Nothing is sent** until you press Enter there.

When the critic has finished, F5 in its tab preselects its last answer, the prompt for the way back and the first tab, so that F5, Enter, Enter is enough. Keys: Shift+Up/Down selects a range, 1-9 the prompt, Left/Right the target of Enter.

In the text each message starts with a line `# USER` or `# AGENT claude`. Such lines inside of a message, from an earlier handover, are quoted with `> `, and messages left out in the middle are mentioned.

The text comes from the session which the agent saves, not from the screen, so it is complete and has its original Markdown. Of the agent only its answers are listed, not its progress reports. When it was woken up again by a background job, all its final texts since your last message make one answer. When it has not finished, the window says so.

**codex does not tell which session belongs to which window.** When several are possible, the window offers a list on top: check that the right one is chosen. `claude` and `agy` are always exact.

## Quick prompts

All are in `~/.config/agentterm-prompts.md`; "Edit prompts…" opens it. Each starts with `## name` and is a button:

| Name | Where |
|---|---|
| `## review` | in the window of F5; the selected messages are added below the text |
| `## implement (back)` | the same; the first of these is chosen when an answer returns to the author |
| `## go on (box)` | above the box for messages; a click writes the text into the box |

`{from}` is the name of the agent. `{conversation}` places the messages elsewhere than at the end; `{answer}` and `{task}` insert only the words of the agent, or only yours, without marks. Changed `(box)` buttons appear when you switch tabs.

## Opening files

| Action | Result |
|---|---|
| click | opens the file; switch **open by click**, bottom right |
| Ctrl+click | the same, works also when the switch is off, and says so when there is no such file |
| rest the mouse on a name | preview of the image, first 30 lines of a text, or content of a directory; switch **preview** |
| F2 | recent files, newest first: type to filter, Up/Down, Enter or double click opens, Esc closes |

- If only the end of a path is known and several files match (`conf.py`), you get a list to choose from.
- Plain click and preview react only to words with `/` or `.` inside. Use Ctrl+click for a directory called just `src`.
- F2 shows files of the project directory, plus files named with full path in the newest `claude` and `codex` log for that directory. This includes images in temporary directories.
- Web links open in the browser. `.desktop` files are refused, because opening them would start a program.

Which program opens a file is decided by the desktop, not by agentterm. To see or change it:

    xdg-mime query default image/png
    xdg-mime default org.xfce.mousepad.desktop text/plain

## Writing

The box below the terminal is shown for agents and hidden for shells. In a shell it appears when you start an agent and disappears when the agent ends. Drag its upper edge to make it taller.

| Key | In the box | In the terminal |
|---|---|---|
| Enter | sends the message | as usual |
| Shift+Enter | new line | new line in the agent's own prompt |
| Ctrl+Z, Ctrl+Shift+Z | undo, redo | goes to the program |
| Ctrl+C | copies the selection of the box, or of the terminal; if nothing is selected and the box is empty, interrupts | copies the selection; without one, interrupts |
| Ctrl+V | pastes text; an image is saved and its path inserted | the same |
| Esc | goes to the agent | as usual |
| Up, Down, Enter, Tab, Shift+Tab, Page Up/Down | go to the agent **while the box is empty**, so its menus and questions can be answered | as usual |
| F4 | hides the box | shows it |

- For suggestions after `/` or `@`, click into the terminal and type there: the box sends its text only on Enter.
- Ctrl+C in the terminal removes the selection after copying, so that the next Ctrl+C interrupts.
- While an agent uses the mouse, select text with **Shift+drag**.

## Files it writes

| Path | Content |
|---|---|
| `~/.config/agentterm.json` | the two switches |
| `~/.config/agentterm-prompts.md` | prompts for F5, yours to edit |
| `~/.cache/agentterm/*.png` | pasted images; never deleted automatically |

The font is taken from the settings of xfce4-terminal, if there are any.

## When something does not work

| Problem | Reason and help |
|---|---|
| A click opens claude's own text panel on the right | agentterm did not recognize a file there, so claude got the click. Try Ctrl+click: the line at the bottom says what was looked for. Esc, or a click on `← back`, closes the panel. |
| A click does nothing | Try Ctrl+click: the line at the bottom says what was looked for. Paths with spaces are found only if the agent sent a hidden link. |
| "only a part of it was searched" | Searching stops after 0.7 s in a very large project. Start in a subdirectory. |
| A file is not found by its short name | `.git`, `node_modules`, `target`, `__pycache__`, `venv`, `.venv` and `.cache` are not searched. A full or relative path works there too. |
| F5: "cannot read the session" | A new version of the agent probably changed its format. Run `test/logs.py` and compare with a real log; the code is in `sessions.py`. |
| F2 lacks files of `agy` outside the project | Its log is not read; only `claude` and `codex` logs are. |

## How it works

**Started as a shell** (`follow`): twice a second it looks which program runs in the terminal and in which directory. That directory is the project for clicks, previews and F2.

GTK 3 with VTE, the terminal library which xfce4-terminal uses too. The window is in `agentterm.py`, reading of saved sessions in `sessions.py`.

**Finding the file** (`files_at`, `candidates`, `resolve`), in this order:
1. *Hidden link* (OSC 8), which the agent attaches to the text. The three agents write it differently: `claude` as a relative path, `codex` as `file://computer/path`, `agy` as `file:///path#L1-L5`. They do not attach it to every file, so the next steps are needed.
2. *Visible text* under the mouse. Agents break long paths into lines themselves, so neighbouring lines are joined and the longest existing path wins. It is tried from the project directory, then from the directory of the running program.
3. *Search by the end of the path* in the project and in the session logs, remembered for 5 s.

**Things learned the hard way**
- VTE counts rows of full-screen programs from an offset which the scrollbar does not show. `top()` finds it by comparing with the visible text.
- Since VTE 0.76 (Ubuntu 24.04) `get_text` and `get_text_range` return None in Python; the `..._format` functions replace them.
- VTE sends the same code for Enter and Shift+Enter. We send a line feed (Ctrl+J) for Shift+Enter; all three agents accept it.
- A message is pasted first and Enter follows 0.2 s later, so that agents do not take the Enter as part of the pasted text.

## Tests

    ~/git/AutoCrunchCoder/agentterm/test/run.sh

Takes a few seconds, needs `xvfb-run` (package `xvfb`) and does not touch your desktop. `check.py` replays recorded output of each agent (`test/*.raw`), rests the mouse on every file name and clicks it with real mouse events. `keys.py` checks keys, clipboard, the box and the file list. `shell.py` goes to a project in a shell and starts (fake) agents there. `logs.py` checks reading of sessions, `tabs.py` tabs and a whole round of F5, `menus.py` the menus with real clicks. The recordings mention files in `~/git/slimgl` and `~/git/dftbplus`, so these must exist. `SHOT=/some/directory` in front saves pictures.

New versions of the agents may change how they write links. If clicks stop working for one agent, this is the first thing to look at.

## Later, if needed
Rewriting in C or Rust: same GTK and VTE, less memory. Not needed now.
