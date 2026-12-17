---
name: fly-sprites
description: Create, run commands on, keep alive, copy files to and from, checkpoint and destroy Fly.io sprites with `fly sprites` (flyctl), including agents running on a sprite and reaching one over hc. Use whenever a task names a sprite or needs a throwaway cloud Linux machine.
---

# Fly sprites

A sprite is a Fly.io microVM that keeps its filesystem while it sleeps and has no compute charges while idle. This
skill was written against Sprites 1, where each sprite measured 8 vCPUs (AMD EPYC) and about 15 GB of memory.
Sprites 2, generally available since 2026-12-15, has a new orchestrator, new storage and other sizes, so check the
keep-alive notes below before relying on them there.

On Sprites 1 the CPUs are not throttled like Fly's shared-cpu Machines: the VM has no CPU quota (`cpu.max` reads
`max`), and steal time stayed under 0.4% through hours of multi-core load. Fly does not say whether the cores are
dedicated, so measure before trusting a sprite with a long benchmark.

- Ask the user before creating a sprite: it bills while awake, and an organization may cap how many it holds.
- Pass `-o <org>` when there is no default organization. `fly sprites use <sprite>` sets the default sprite for the
  current folder.

## Commands

| need | command |
|---|---|
| create | `fly sprites create <name> --skip-console --label project:<project>` |
| list, details | `fly sprites list`, `fly sprites info <sprite>` |
| run a command | `fly sprites exec -s <sprite> -- <cmd> [args]` (flags before `--`; `--stdin` feeds a pipe, `--dir`, `-e K=V`) |
| interactive shell | `fly sprites console -s <sprite>`, or `exec --tty`; Ctrl+\ detaches, `fly sprites attach` returns |
| copy files | `fly sprites file push` / `pull` |
| save, roll back | `fly sprites checkpoint`, `fly sprites restore` |
| sessions | `fly sprites sessions` |
| forward ports | `fly sprites proxy` |
| end it | `fly sprites destroy -s <sprite> -y` |

Never run `ssh <sprite>.sprite`: its `fly sprites proxy --ssh` has killed running agents mid-command.

## Keeping jobs alive

- A sprite suspends its processes while no exec session is connected. Keep one open for as long as a job runs, and
  give that hold a time cap so it never outlives the job.
- An exec session closes with "websocket: close 1000" about once an hour and kills its children. Start jobs detached:
  `setsid nohup sh job.sh > out 2>&1 < /dev/null &`.
- A sprite with no open exec can also restart its environment (dmesg shows an NBD disconnect and an ext4 remount),
  which kills even detached jobs. Run a local keeper that re-opens the hold after each drop, for example
  `fly sprites exec -s <sprite> -- sh -c 'while [ ! -e job.done ] && pgrep -f "pat[t]ern" >/dev/null; do sleep 60;
  done'`, and stops once the job is done or gone.
- `fly sprites exec` against a destroyed sprite prints nothing instead of failing, so a hold waiting for a "done" line
  runs to its cap. Stop the hold when you destroy the sprite.
- Pipe output through `grep --line-buffered` and run Python with `-u`, so a killed run keeps its finished lines.

## Over hc

hc reaches a sprite through `fly sprites exec` in ssh's place (sprites run no SSH server):

```sh
hc machine add --via 'fly sprites exec -s <sprite> --stdin -- sh -c' --name <sprite> --temp --install
```

A `--temp` machine has dropped out of `hc machine ls` after a while: add it again the same way. Remove it with
`hc machine rm <sprite>` when the sprite goes, and use the same name in Fly and hc.

`hc exec --on <sprite>` ends what it started when it returns, `setsid nohup` jobs included (seen on Linux with hc
0.1.21). Start long jobs with `hc run --bg --outlive-parent --on <sprite>`, or through `fly sprites exec` as above.

## Moving files

Give a sprite no Git or cloud credentials. Results come back over hc or flyctl, and you commit them from a machine you
control.

| what | command |
|---|---|
| a folder or binary, down | `hc exec --on <sprite> 'tar -C <parent> -czf - <dir>' > <dir>.tgz` |
| a folder or binary, up | `tar -czf - <dir> \| hc exec -i --on <sprite> 'tar -C <parent> -xzf -'` |
| one text file | `hc file read --on <sprite> <path>`; pipe into `hc file write --on <sprite> <path>` |
| without hc | `fly sprites file pull` and `fly sprites file push` |
| code | the sprite clones and pulls over https |

When copying a checkout up, skip `.env*`, `.ssh`, `.aws`, `.config`, `.claude` and other credential files, checkpoint
before running an agent, and check for conflicts before copying changes back.

## Agents on a sprite

- Log the agent in on the sprite with a token written straight to a file there. Never paste a token through a
  session's context.
- Give it a worktree and a task file that says it runs on a sprite, has no credentials, commits nothing, caps its
  processes under `nice`, and ends by writing a report.
- Start it detached with the prompt on stdin, as in `setsid nohup claude -p --model <model> < TASK.md > run.log 2>&1 &`.
  A prompt passed as an argument shows in `ps`, so a `pkill -f` of a script the task names can kill the agent itself.
- Hold the sprite awake while it runs (above), then copy back its report and the worktree's full diff, untracked files
  included, apply the diff in a worktree of your own, rerun the checks there, and commit.
- An agent elsewhere that drives a sprite reaches it only with `hc exec --on`, `hc file --on` or `fly sprites exec`,
  and never logs in or copies credentials there.
- With no more tasks, copy everything back, then `fly sprites destroy -s <sprite> -y` and `hc machine rm <sprite>`.
