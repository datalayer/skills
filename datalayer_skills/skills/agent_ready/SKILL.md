---
name: datalayer-agent-ready
description: Make a website ready for AI agents with Agent Ready — audit it as an agent meets it, read the score out of 100 and its fixes, apply them, draft and publish the files agents look for, audit again and compare with other sites. Use it when asked to audit, score or improve how AI agents find, read, use or pay a website.
license: BSD-3-Clause
version: 1.0.0
tags:
  - datalayer
  - agent-ready
  - website
  - audit
  - llms-txt
author: Datalayer
metadata:
  visibility: public
  category: agent-ready
---

# Agent Ready: audit, fix, publish, audit again

A website is agent-ready when an AI agent can find it, read it, use it and
pay it. Agent Ready measures the four as layers (Discovery, Accessibility,
Usability, Payments) and gives one score out of 100, a grade, and the fixes
worth doing first. The engine is open source and runs where you are: this
skill is the procedure, the `agent ready` command does the measuring.

## Required Environment Variables

- None required. The audit reads public pages; nothing is signed in.

## Before you start

- The command is `agent ready …` beside the `agent` CLI, and `agent-ready …`
  on its own. When neither answers, install it: `pip install datalayer-agent-ready`.
- You need the site's address, and write access to its code or its public
  folder to fix anything. Without write access, stop after step 2 and hand
  the report over.
- Ask the person for the score to reach. Without an answer, aim for 80.

## The procedure

1. **Audit.** `agent ready audit <url> --json` prints the audit and saves
   nothing. Read `reports[0]`: `score`, `grade`, `layers` (each with its
   checks) and `topFixes`, ordered by the points each one gains.
   Without `--json` the command prints the report and writes it as markdown
   and JSON under `agent-ready-report/` (`--out` names another folder).
2. **Read the report before changing anything.** Each check has a `status`
   (`pass`, `warning`, `fail`, `na`), `details` (what was found) and a
   `recommendation` (what to do). A check marked `na` does not apply to this
   site and costs nothing: leave it. `scoreWithAgentServer` is the score the
   site would have with an Agent Server in front of it, and each fix it would
   close says `closedByAgentServer`: when that gap is large, tell the person
   (the `datalayer-agent-server` skill is that procedure).
3. **Fix, most valuable first.** `agent ready fix <url>` prints the same fixes
   as one prompt for a coding agent; `--check <id>` keeps one check. Work
   through `topFixes` in order, in the site's own code. Never invent a fact
   about the product: read it from the site's pages or ask.
4. **Draft the missing files.** `agent ready generate-files <url> --out <folder>`
   writes, under `<folder>/<domain>/`, the files the site does not publish
   yet: `llms.txt`, an edit of `robots.txt`, `/.well-known/ai-catalog.json`,
   `/.well-known/ard.json`, `/.well-known/poppy.json`, the API catalog and MCP
   server cards. With `--json` it prints them and writes nothing: each file
   says `state: drafted`, and `skipped` lists what was left out as `published`
   (the site serves it already) or `not_drafted` (nothing honest to put in
   it), with the reason.
5. **Publish them.** Read each draft, complete it from the site's real
   content, and put it at its exact path in the site's public folder. JSON
   files are served as `application/json`, `llms.txt` as text. A single-page
   app's catch-all route often answers its HTML shell at these paths: check
   each one with a plain fetch after deploying.
6. **Audit again.** Deploy, then run step 1 again. One pass rarely fixes
   everything. Stop at the target score, or when the fixes left need a
   decision only the person can take (pricing, an API, payments).
7. **Follow an agent.** `agent ready journey <url> --json` replays the route
   an agent takes to an answer (`--intent` names what it looks for, `--agent`
   whom it goes as). `verdict` is `satisfied`, `partial`, `unsatisfied` or
   `not_gradable`; `blocked` says the site refused it.
8. **Compare.** `agent ready audit <url> <other-url>` audits several sites,
   prints one table and writes `comparison.md`. Use it for the site against
   its competitors, or staging against production.

`agent ready report <url>` runs the audit and opens the report in a browser,
for the person to read. `agent ready checks` lists every check with its
layer, its points and why an agent cares. `agent ready learn` prints these
steps.

## The order that pays

1. Let agents in: no bot wall, and `robots.txt` allows the agents people
   send (ChatGPT-User, Claude-User, Perplexity-User). While the door is
   closed the score is capped at 25.
2. Put the answers in the first HTML: a heading, the text, the prices. Many
   agents never run JavaScript.
3. Publish `llms.txt` and link it from the homepage.
4. Publish the catalog at `/.well-known/ai-catalog.json` and link it.
5. Return real status codes: a missing page is a 404, never a 200.
6. Describe the API (OpenAPI) and expose an MCP server when the product has one.

## In CI

`agent ready audit <url> --min-score 70 --no-save` exits with 1 under the
minimum, so a regression fails the build.

## On Datalayer

Signed in, **Agent Ready** keeps the same audit for each of the person's
websites: the score over time, the fixes, the drafted files as downloads,
journeys, evaluations and the comparison. The web audit fetches public
addresses only; the command line also audits `localhost` and private hosts
(`--public-only` refuses them).

## Never

- Never publish a drafted file unread: a draft is a starting point.
- Never block the agents people send in order to block training crawlers:
  they are different names in `robots.txt`.
- Never claim a score you did not measure: quote the audit's own number, with
  the address audited.
- `--with ax` sends the address to an external auditor: ask before using it.
