---
name: datalayer-agent-governance
description: Govern what agents may do on Datalayer — read and set the permission of each gateway tool, list and decide the approvals that wait on a person, read the audit log of every call and decision, and check the signed receipts. Use it when asked what an agent is allowed to do, why a call was held or refused, or for a record of what agents did.
license: BSD-3-Clause
version: 1.0.0
tags:
  - datalayer
  - agent-server
  - governance
  - permissions
  - approvals
  - audit
author: Datalayer
metadata:
  visibility: public
  category: agent-server
---

# Governing an agent's actions

On Datalayer every tool call an agent makes through the gateway is decided
first: allowed, held for a person's approval, or denied. The decision comes
from permissions set at three levels (personal, team, organization), every
call and decision is written to an audit log, and each decision is kept as a
signed receipt. This skill is how to read and change the four, with the
`agent` CLI. The same things are pages of **Agent Server** on Datalayer:
Actions, Permissions, Approvals and Activity.

## Required Environment Variables

- None required. The commands act as the person signed in on this machine
  (`datalayer sign in`).

## Optional Environment Variables

- `DATALAYER_API_KEY`: the commands use it when it is set, in place of the
  sign-in. Never ask for a key in the conversation and never print one.

## Rules before any change

- **Reading is yours to do. Changing a permission or deciding an approval is
  the person's decision**: say what you found and what you would change, and
  act only on their explicit answer for that change.
- Never approve a call you asked for yourself, and never loosen a rule to
  make your own task pass.
- A change at the team or organization level affects other people: name who.

## Permissions: what each tool may do

1. `agent permissions tools` lists the gateway's tools: the server each
   belongs to, its class, today's decision (`allow`, `ask`, `deny`) and the
   level that decided it. `--json` for a list to read by program; `--level`
   (`personal`, `team` or `organization`, with `--team <uid>` or `--org <uid>`)
   shows one level's own words.
2. `agent permissions show` lists the skills withheld and the guards required
   or disabled (`--harness <name>` for what applies on one harness).
3. `agent permissions set <tool> <decision>` sets a tool to `allow`, `ask`,
   `deny` or `inherit` (back to what the level above says), at
   `--level personal` unless another is named.
4. `agent permissions approve <tool>` approves a tool's current definition,
   so a tool whose definition changed stops being asked about. Read the new
   definition first (`agent mcp describe <tool>`).
5. `agent mcp policy` prints the effective policy for the person's token,
   every level intersected, with the level that decided each rule;
   `agent mcp policy get` shows one level's own rules (`--org`, `--team`).

The stricter level wins: a tool an organization denies cannot be allowed by
a team or a person.

## Approvals: the calls that wait

1. `agent approvals ls` lists the tool calls waiting on the person
   (`--agent <agent>` for one agent's, `--tool <tool>` for one tool's,
   `--status` for decided ones, `--json`).
2. Read each one to the person: the agent, the tool, what it would do, and
   the reason it was held.
3. On their answer: `agent approvals approve <id>` lets the waiting run go
   on; `agent approvals reject <id>` refuses it. `--note "<why>"` is kept
   with the decision (the agent is told a rejection's note). The start of an
   id is enough.

An approval holds for that call only. A rejected call is not to be retried
in another form.

## Activity: what agents did

- `agent mcp audit` is the audit log: every call and decision. Narrow it with
  `--agent`, `--tool`, `--decision allowed|refused`, `--outcome ok|error|is_error`,
  `--since` and `--until` (ISO 8601, UTC), `--task`, `--org`, `--team`,
  `--user`; `--limit` up to 500, `--cursor` continues a page.
- `agent mcp audit --export jsonl --file audit.jsonl` (or `csv`) writes
  everything the filters select, for an auditor.
- `agent mcp activity` says what is going on now: connected clients, bound
  sandboxes, running tasks, today's counts.
- `agent mcp alerts ls` lists the alert rules that fired, for an
  organization's owners and auditors; `agent mcp forwarding` says whether the
  audit reaches the organization's own system of record.

To answer "why was this refused?": find the row in `agent mcp audit --tool <tool> --decision refused`,
read its reason and the level that decided, then show that level's rule with
`agent mcp policy get`.

## Receipts: the proof

Each decision is kept as a signed receipt, chained to the one before it, so
a record cannot be changed or removed unnoticed. On Datalayer they are on
**Agent Server › Permissions**, with a **Verify** that checks the hashes, the
signatures and the chain against the published keys. By program, with the
person's own token, under `/api/ai-agents/v1/server` on the Datalayer AI
Agents address (`DATALAYER_AI_AGENTS_URL`):

- `GET /receipts` lists them, newest first (`agent`, `tool`, `decision`,
  `since`, `until`, `session`, `limit`, `cursor`);
- `POST /receipts/verify` with `{"session": …}` or `{"agent": …}` verifies a
  chain and says where it breaks, if it does;
- `GET /keys?agent=…` gives the public keys an agent's receipts verify with.

A verification that fails is a finding to report as it is, with the sequence
number it names: never explain it away.

## Conformance

`agent conformance standards` lists the standards of the catalogue;
`agent conformance aarm controls` lists AARM 1.0's controls, and
`agent conformance aarm components` its seven components, each with its tests
and its state.

## Never

- Never set `allow` on a tool that sends, buys or deletes without the person
  naming that tool.
- Never export an audit log to anywhere but the place the person named.
- Never quote a tool call's arguments from the log into a public place: they
  may hold personal data.
