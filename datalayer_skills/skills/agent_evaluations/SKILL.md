---
name: datalayer-agent-evaluations
description: Test a website with real coding agents — give Claude Code, Codex or Gemini CLI a goal on the site, grade the answer against the site's own pages, compare agents and levels of help in a set, and bundle the results for Agent Ready on Datalayer. Use it when asked whether agents actually succeed on a site, beyond its audit score.
license: BSD-3-Clause
version: 1.0.0
tags:
  - datalayer
  - agent-ready
  - evaluations
  - website
  - journeys
author: Datalayer
metadata:
  visibility: public
  category: agent-ready
---

# Evaluations: do real agents succeed on the site?

An audit says what a site offers agents. An evaluation says what happens
when one tries: a coding agent installed on this machine is given a goal
about the site, with no help, and its answer is graded. A set repeats that
across goals, agents and levels of help, and shows where agents drop off.

## Required Environment Variables

- None required. A run uses the coding agents installed on this machine,
  each with the account it is signed in with.

## Before you start

- The command is `agent ready run …` (or `agent-ready run …`); when it does
  not answer, `pip install datalayer-agent-ready`.
- **A run spends the person's usage of the agent it runs.** One run is one
  conversation; a set is goals × levels × agents × repeats of them. Say the
  count and ask before launching a set.
- `agent ready run agents` lists the agents a run can use and which are
  installed here. With none installed, say so and stop: the audit and
  `agent ready journey` (which needs no agent) are what is left.

## One goal

1. Write the goal as a person would ask it, with an answer the site holds:
   "What does the Pro plan cost a month?", not "Check the pricing page".
2. `agent ready run "<goal>" --domain <site> --json` runs it with one agent
   and grades the answer.
3. Read the verdict: `satisfied`, `partial`, `unsatisfied` or `not_gradable`,
   with the signals behind it (did the agent open the site, which pages the
   answer cites, was it refused). An answer that is right but never opened
   the site came from the model's memory: it says nothing about the site.
4. `agent ready run view <id>` shows a saved run again (`--json`; `--spec`
   prints the request file that runs it again). Runs are saved under
   `agent-ready-runs/`.

## A set: goals, levels of help, agents

1. Choose 1 to 5 goals and 1 to 4 agents.
2. Choose the levels of help, each adding one thing to the goal:
   `need` (the goal as written), `brand` (the brand is named), `docs` (the
   documentation's address is given), `exact` (the page to start at is given).
3. Preview and launch:

   ```bash
   agent ready run set create "<goal>" "<goal>" --domain <site> \
     --agents <agent>,<agent> --levels need,brand,docs,exact \
     --brand "<Brand>" --docs <docs address> --exact <page address> --repeat 3
   ```

   It prints what it will run and asks. `--yes` launches without asking and
   is needed where no one is at a terminal: pass it only after the person
   agreed to the count. `--repeat` is 1 to 10 runs per goal, level and agent;
   `--timeout` the seconds an agent may take; `--check "N:name=instructions"`
   adds a check of your own to goal N.
4. A request file does the same, to keep and run again:
   `agent ready run init set.yaml --set` writes a starter,
   `agent ready run validate -f set.yaml` checks it and starts nothing,
   `agent ready run set create -f set.yaml` runs it.
5. `agent ready run set list` and `agent ready run set view <id>` read the
   sets again.

## Reading a set

Read where agents start succeeding as help is added:

- Fails at `need`, succeeds at `brand` or `docs`: agents do not find the
  site. The work is in Discovery (the audit's first layer).
- Still fails at `exact`: agents reach the page and cannot get the answer out
  of it. The work is in Accessibility and Usability: content in the first
  HTML, a readable pricing page, an API.
- Refused by the site: a bot wall or `robots.txt`. Fix that first; nothing
  else counts behind a closed door.

A few runs are an early signal, not a measurement: say how many runs a
figure rests on, and repeat before concluding.

Then go back to the audit for the layer that fails (`agent ready audit <site>`,
the `datalayer-agent-ready` skill), fix, and run the same set again to see
the change.

## Share the results

`agent ready run bundle --site <site>` writes every saved run and set of the
site into one file, `agent-ready-results.json`. It carries the goals, the
verdicts and the signals; the prompts and the agents' answers stay on this
machine unless `--answers` is given. The person uploads that file on
**Agent Ready › Evaluations** on Datalayer, which shows the matrix by goal,
level and agent beside the site's audits.

## Never

- Never launch a set without the person agreeing to the number of runs.
- Never pass `--answers` without asking: answers may quote what the agent
  found on the machine or the site.
- Never present a verdict from one run as a rate.
