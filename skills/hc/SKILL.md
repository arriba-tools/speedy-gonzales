---
name: hc
description: Run commands, read and write files, and start, message or wait on terminals and agent sessions, here and on other machines, with hc (herdr-core). Use whenever a task touches another machine reached through hc, or an hc terminal.
---

# hc

hc is the herdr-core CLI: terminals that stay alive, here and on other machines over ssh or any command that carries
a shell line. `hc <command> --help` gives the exact flags. Output is JSON when piped, except `exec`, `run` and `read`,
which print text; `--json` gives JSON anywhere.

Never stop or restart the core (`hc server stop|restart`) without the user: every program in its terminals goes with
it, including an agent session running there. On macOS, programs started in an hc terminal run under Herdr Core.app,
so privacy grants such as Full Disk Access go to Herdr Core, not to the terminal app.

## Commands

| need | command |
|---|---|
| run one command, get its output and exit code | `hc exec --on <m> '<shell line>'` |
| feed it what is piped in | `... \| hc exec -i --on <m> '<shell line>'` |
| read, write or edit a text file | `hc file read\|write\|edit --on <m> <path>` (`write` takes stdin, `edit --old X --new Y`) |
| start a program in a terminal that stays alive | `hc run --bg --on <m> --name <name> --cwd <dir> <cmd>` |
| list, inspect, read terminals | `hc ls`, `hc get <t>`, `hc read <t>` |
| type into one | `hc send <t> '<text>'` (pastes and presses enter), `hc keys <t> <key>...` |
| wait for a terminal or your child terminals | `hc wait <t>`, `hc wait <t> --output X`, `hc wait --children any\|all` |
| copy a file beside a terminal | `hc put <t> <file>` |

A terminal is `t7`, a name, or `machine/t7` for one elsewhere. With `--on`, the default working directory is that
machine's home. `hc wait --output X` sees only output printed after the wait starts, so check `hc read` first or
start the wait before whatever prints X.

## Machines

- `hc machine ls` lists them and their state. After the local machine sleeps, check it before relying on hc: remote
  machines can drop to `needs_login`. `hc machine login <m>` logs one in again; it asks for a password or code, so
  leave it to the user.
- Add one reached over ssh: `hc machine add <ssh-host> --install`. One without ssh: `--via '<command> sh -c' --name <m>`,
  where the command passes bytes both ways and asks nothing. Mark a sandbox with `--temp`.
- `hc machine update` copies this hc there and restarts it there; its terminals keep running.

## Rules

- `hc exec` runs one quoted string through `sh -c`, here and remotely; several arguments run as given, without a
  shell. That `sh` is not a login shell, so PATH may lack what your login shell adds: wrap the command as
  `bash -lc '...'` or `zsh -lc '...'` when it needs those tools.
- `hc exec` ends the program and everything it started when it returns and at `--timeout` (default 60 s, at most
  600). Over `--on` to Linux that includes jobs backgrounded with `setsid nohup ... &` (hc 0.1.21); a local `hc exec`
  on macOS has left them running, so rely on neither. Run installers and anything long with `hc run --bg
  --outlive-parent`, or on Linux as `systemd-run --user --unit=<name> --working-directory=<dir> <cmd>`, which
  survives.
- A terminal kills its child processes when its own program ends, and `hc run` ends a child terminal with its parent
  unless `--outlive-parent`. Start long runs outside the terminal (above), so ending it costs nothing.
- Wait with `hc wait` for terminals, never with a sleep loop. For a log line, file or process on a machine, use a
  waiter that blocks until it happens, such as `wait-arriba ... --on <m>`.
- `hc send` wraps the text in an `<hc>` tag, so a slash command sent that way reaches an agent as text. Type it with
  `hc keys`, one key name per argument (a character is its own name, `space` types a space), read the screen with
  `hc read`, and press `enter` only when the line reads exactly the command.
- Names are 1–32 of `a-z 0-9 - _`, unique among live terminals. hc refuses one that looks like an address (`t5c`).
- Clean up only terminals you started.

## TTYs and passwords

- `hc run` gives a program a TTY and `hc exec` does not. A tool that asks only on a TTY, such as a package manager
  confirming an upgrade, waits for an answer in an `hc run` terminal and goes ahead under `hc exec`.
- `sudo` cannot prompt under `hc exec`. Ask the user how to supply a password.

## Windows

- When Git Bash is installed, run shell commands through it so one script serves every machine:
  `hc exec --on <m> -- 'C:\Program Files\Git\bin\bash.exe' -lc '...'`. Windows programs may end lines with CRLF,
  and bash's `read` keeps the CR.
- A run that must outlive its terminal: `Invoke-CimMethod Win32_Process -MethodName Create -Arguments
  @{CommandLine='conhost.exe --headless cmd.exe /c <script>.cmd'}`, with every quoted argument inside the `.cmd`,
  since `conhost --headless` drops quotes from its own command line.
- If hc runs in the interactive desktop session, `Start-Process -Verb RunAs` raises a UAC prompt that someone must
  answer. It needs `-Wait`, or the elevated child dies with the terminal. Tell the user before raising one.

## Files

Settings: `~/.config/herdr-core/config.toml`. Templates for `hc run <template> "<task>"`:
`~/.config/herdr-core/templates/` (`hc templates` lists them).
