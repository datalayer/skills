---
name: datalayer-agent-operate
description: Build, publish and operate an agent on Datalayer with the agent CLI — write and validate its agentspec, save and deploy it, launch it on a runtime, talk to it, follow its sessions, pause, resume and delete it, and keep it always-on. Use it when asked to create, run, stop or check an agent from a terminal.
license: BSD-3-Clause
version: 1.0.0
tags:
  - datalayer
  - agent-studio
  - agents
  - cli
  - sessions
author: Datalayer
metadata:
  visibility: public
  category: agent-studio
---

# Build, publish and operate an agent with the `agent` CLI

An agent on Datalayer is defined by an **agentspec** (its model, instructions,
tools, skills and guardrails), runs on a **runtime**, and talks in
**sessions**. Agent Studio does all of this in pages; the `agent` command
does the same from a terminal, which is what this skill uses.

## Required Environment Variables

- None required. The commands act as the person signed in on this machine
  (`datalayer sign in`; `--no-browser` where no browser can open).

## Optional Environment Variables

- `DATALAYER_API_KEY`: the commands use it when it is set, in place of the
  sign-in. Never ask for a key in the conversation and never print one.

## Words to keep straight

- An **agent** is always an agent. **Always-on** is an attribute of one: it
  stays on a runtime of its own instead of stopping when its session ends.
- A **session** lives on one agent and is named by its address,
  `<agent>:<session>`. Use the address as printed; never build one.
- A **runtime** is where an agent runs. Pausing keeps its conversations and
  its uid and removes its compute; deleting it is the only real end.
- A cloud runtime is billed by the second while it runs. Say so before
  launching one, and pause or delete what you launched when the work is done.

## Build

1. `agent specs init <id>` writes a new agent's folder with its spec
   (`--python` for an `app.py` beside it, `--from <example>` to start from an
   example, `--examples` to list them). A folder that is there is never
   overwritten.
2. Edit the spec: what the agent is for, its instructions, its tools and
   skills. `agent specs ls` and `agent specs search <words>` show the specs
   that exist, to start from one that is close.
3. `agent specs validate <file>` runs the instant checks; `--tests` also its
   test conversations, `--safety` the safety set every agent runs, `--strict`
   fails on what needs attention too, `--json` for the report.
4. Try it: `agent specs run <file> --ask "<question>"` asks one question and
   prints the answer (`--local` on this machine, `--cloud` on Datalayer,
   `--web` serves it in a browser here).

## Publish

1. `agent specs push <file> --agent <id>` saves the file as an agent, as the
   Studio saves it. A file that is not ready is refused; a changed spec is
   the next version, and the one before is kept.
2. `agent specs address <slug>` says whether an address is free.
3. `agent specs deploy <id>` deploys a version at the agent's hosted address
   and prints the address and the snippet that embeds it (`--slug` on a first
   deploy, `--version` for a version other than the latest,
   `--visibility` for who may open it).
4. `agent specs deploy <id> --always-on --spend-limit <amount>` keeps it on a
   runtime of its own, paid by the person, within that daily limit;
   `--not-always-on` turns it off. Ask for the limit: never choose one.

`agent specs pull <id>` writes an agent's spec back to a file, to edit it
and push it again.

## Launch and talk

- **One question, then stop**: `agent --spec <id> --prompt "<message>"`
  launches the agent on Datalayer, prints the answer and stops it. Repeat
  `--prompt` for several turns in one session. `--local` runs it on this
  machine instead; `--keep` leaves the cloud agent running at the end.
- **A runtime to drive**: `agent runtimes create --agent <id> --wait --json`
  creates one and waits until it runs (`--minutes` is how long it is
  reserved, `--name` its given name). Then
  `agent runtimes say <uid> "<message>"` is one turn, the answer printed;
  `--session <session>` makes it the next turn of a session, and without it
  a new session is opened (`--title` names it).
- **Attach** to an agent already running: `agent --runtime <name>`.

## See what runs

- `agent ls` lists the person's agents: uid, name, phase (draft, starting,
  running, pausing, paused, resuming or failed), engine and who is billed.
  `--phase running` keeps one phase; `--json` for a program. Under an agent
  that is failed, or paused with no runtime, the reason is printed: read it.
- `agent runtimes ls` lists the runtimes with their phase, whether each is
  always-on, its agentspec and its sessions; `agent runtimes get <uid>` shows
  one, with the sessions on it.
- `agent runtimes health --agent <uid>` probes one that seems stuck.

## Sessions

- `agent sessions ls` lists the sessions by agent, newest first, each by its
  address (`--agent <id>` for one agent's, `--cloud` or `--local` for one
  place, `--json`).
- `agent sessions show <address>` shows one: where it is, its title, state,
  turns and usage.
- `agent sessions new <agent> --title "<title>"` opens one.
- `agent --resume <uid>` goes on with a session where it lives; `agent --continue`
  with the most recent one that is not ended.
- `agent sessions export <address>` writes the conversation as JSON
  (`--to <file>`); `fork` starts a new session sharing its history; `rename`
  and `delete` do what they say. Deleting is for good: ask first.

## Pause, resume, end

- `agent runtimes pause <uid> --wait --why "<reason>"` pauses a runtime: its
  conversations and its uid are kept, its compute is released.
- `agent runtimes resume <uid> --wait` resumes it on the same uid, every
  session address kept.
- `agent runtimes delete <uid>` deletes a runtime, running or paused. It is
  the only real end and cannot be undone: ask the person first, by name.

After each of the three, check with `agent runtimes get <uid>` (or
`agent ls`) that the phase is the one expected before saying it is done.

## When something fails

1. Read the sentence the command printed: it names what was refused and why.
2. `agent ls` and `agent runtimes get <uid>` give the phase and the
   Operator's reason.
3. A launch that waits and fails is usually capacity or credits: say which
   the message names, and do not launch again in a loop.
4. What still fails is for Datalayer's support, support@datalayer.ai, with
   the command, its output and the agent's uid (never a key).

## Never

- Never leave a runtime you launched running without saying so.
- Never delete an agent, a runtime or a session the person did not name.
- Never turn always-on on, or raise a spend limit, without their explicit
  answer.
- Never put a key, a token or a password in a spec, a file or a message.
