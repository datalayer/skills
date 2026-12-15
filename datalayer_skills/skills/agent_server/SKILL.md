---
name: datalayer-agent-server
description: Put an Agent Server in front of a website — write its configuration and policy, run it as a proxy or as a middleware, check what it serves, connect the website to Datalayer with a DNS proof and a site key, and read what agents read and call. Use it when asked to serve AI agents from a site or to gate what they may do on its API.
license: BSD-3-Clause
version: 1.0.0
tags:
  - datalayer
  - agent-server
  - website
  - mcp
  - policy
author: Datalayer
metadata:
  visibility: public
  category: agent-server
---

# Agent Server: an agent-friendly layer in front of a website

The Agent Server is put in front of a website and its API as they are. To
agents it serves the discovery files (`llms.txt`, `robots.txt`, an API
catalog, an MCP server card), the OpenAPI description, each page as Markdown,
and an MCP endpoint made of the API's operations. Every API request and every
MCP tool call passes a policy first: allow, ask a person, or deny. People get
the website as it is; the site's own pages are never gated.

## Required Environment Variables

- None required: writing the configuration, checking it and running the
  server need none.

## Optional Environment Variables

- `DATALAYER_AGENT_SERVER_KEY`: the site key, read where the server runs,
  only when it reports to Datalayer. The key is the person's to create and to
  set: never write it in a file, a commit or the conversation.

## Before you start

- The command is `agent server …` beside the `agent` CLI, and `agent-server …`
  on its own. When neither answers: `pip install datalayer_agent_server`.
- Know the site's public address (`origin`), where the site answers on its
  server (`upstream`, proxy only), and whether it has an API and an OpenAPI
  description of it.
- Decide with the person what agents may do. Without an answer: reading is
  allowed, everything else asks a person.

## The procedure

1. **Write `agent-server.yaml`** beside the site:

   ```yaml
   name: Acme Shop
   description: Tea and coffee, delivered in Belgium.
   origin: https://shop.example.com      # the public address, as agents reach it
   upstream: http://127.0.0.1:8000       # proxy only: the site it forwards to
   openapi: openapi.yaml                 # optional: the API's OpenAPI 3 description
   policy: policy.yaml                   # required: no policy, no start
   channels: {web: true, api: true, mcp: true}
   api_prefix: /api
   mcp_path: /mcp
   pages:
     - {title: Catalogue, url: /products, description: Everything we sell, with prices.}
   ```

   Every key is checked: an unknown key, a missing policy or an unreadable
   file stops the server with one sentence naming the file. Credentials
   (`authorization`, `cookie`) are not forwarded to the site unless
   `forward_headers` lists them.

2. **Write `policy.yaml`.** The first rule that matches decides; a call no
   rule names is asked about. Classes are `read`, `write`, `send`, `buy`,
   `delete` and `execute`: an operation says its own with `x-agent-action` in
   the OpenAPI description, else `GET` is `read`, `DELETE` is `delete`, and
   `POST`, `PUT`, `PATCH` are `write`.

   ```yaml
   scope: organization
   rules:
     - {name: reading, decision: allow, classes: [read]}
     - {name: refunds, decision: ask, classes: [buy], reason: a person approves every refund}
     - {name: no-deletes, decision: deny, classes: [delete], reason: our staff cancels orders}
   ```

   A rule's `paths` are globs on the HTTP path, so one rule covers an API
   call and the MCP tool made of the same operation.

3. **Check it, starting nothing.**
   `agent server site check --config agent-server.yaml` says what the file
   yields: the documents and their addresses, what is gated, the MCP tools
   with their class, where reporting goes. A refused file is said in one
   sentence, with exit code 1. Fix and check again until it reads right.

4. **Run it**, one of two ways:
   - **A proxy in front of any website** (WordPress, Webflow, a static site):
     `agent server proxy --config agent-server.yaml` listens on `0.0.0.0:8770`
     (`--host`, `--port`) and forwards what it does not serve itself to
     `upstream`. Point the site's public address at it.
   - **A middleware in a Python web app** (FastAPI, Starlette, any ASGI app):

     ```python
     from agent_server.site import AgentServerMiddleware, load_config

     app.add_middleware(AgentServerMiddleware, config=load_config("agent-server.yaml"))
     ```

5. **Verify what agents get**, from outside:
   `curl <origin>/llms.txt`, `<origin>/robots.txt`,
   `<origin>/.well-known/api-catalog`, `<origin>/.well-known/mcp/server-card.json`,
   `<origin>/openapi.json`, and a page as Markdown:
   `curl -H 'Accept: text/markdown' <origin>/products` (or `<origin>/products.md`).
   Then measure the gain: `agent ready audit <origin>` (the
   `datalayer-agent-ready` skill).

6. **Decide the calls that wait.** A call the policy asks about is answered
   `403` with `{"error": "approval_required", "approval": {"id": …}}`. The
   operator grants or refuses it in the console
   (`agent server proxy --config agent-server.yaml --console-port 8771`, on
   this machine only unless `--console-host` and `--console-token` are
   given); the agent then sends the same call again with the header
   `Agent-Approval: <id>`, once. Never grant an approval yourself on a
   person's behalf: tell them what waits and why.

## Connect the website to Datalayer

Connected, the website's Agent Server reports what AI agents read and call,
and the person sees it on Datalayer under **Agent Server**. The person does
these steps, signed in, on **Agent Server › Connect › Website**; guide them
and do the parts that are yours (the DNS record when you manage the DNS, the
files, the server).

1. **Add the website** by its address. Datalayer gives a DNS TXT record to
   prove the domain: named `_datalayer-site.<host>`, holding
   `datalayer-site=<token>`. Add it at the DNS provider, then **Check now**.
   Until the domain is proven, what the server reports is refused.
2. **Choose how it runs**: the middleware or the proxy (step 4 above).
3. **Download `agent-server.yaml` and `policy.yaml`** from the page: they
   carry the origin and the `report` block with the address events go to.
   Merge them with what you wrote; keep `report.key_env` and never add a
   `key:` line (it is refused).
4. **Create the site key** on the page. It is shown once. The person sets it
   as `DATALAYER_AGENT_SERVER_KEY` in the environment of the server. Start
   the server; `agent server site check` then says
   `reporting: to <host>, site key present in DATALAYER_AGENT_SERVER_KEY`.
5. **Read the live check** on the page: each file the server serves, `Live`,
   `Missing` or `No answer`, and when the last event arrived.

The same steps exist as an API for a person's own token (never an agent's),
under `/api/ai-agents/v1/server` on the Datalayer AI Agents address
(`DATALAYER_AI_AGENTS_URL`): `POST /sites` with `{"origin"}`,
`POST /sites/{uid}/check`, `GET /sites/{uid}/config?mode=proxy|middleware`,
`POST /sites/{uid}/keys`, `GET /sites/{uid}/live`, `GET /sites/{uid}/reads?days=7`.

## Read what agents do

- On Datalayer, **Agent Server › Traffic** shows the requests by agent and by
  day, and **Pages** what agents read most, which files were served and the
  API and MCP calls by decision (allowed, asked a person, refused).
- On the server itself, the console's **Activity** lists the last decisions;
  `activity_log: activity.jsonl` in the configuration keeps every decision as
  one JSON object a line.

An event carries the time, the kind (`page.read`, `file.served`, `api.call`,
`mcp.call`), the path, the status, the agent's family and the decision. It
never carries a query string, a body, a header, an IP address, a cookie or a
tool's arguments, and people's page views are never reported.

## Limits to say plainly

- Python (ASGI) and the proxy only: no Node.js middleware.
- An agent's identity is what its `User-Agent` says: it is not verified.
- Approvals and counts live in the server's memory; only the activity log is
  kept, when `activity_log` is set.
- No payments. The MCP endpoint serves tools only.
- A website holds at most 5 active site keys; a person connects at most 5
  websites.

## Never

- Never put the site key, a console token or any credential in
  `agent-server.yaml`, in `policy.yaml` or in a message.
- Never loosen a policy to make a call pass: a refused or held call is the
  policy working. Report it and let the person change the rule.
- Never expose the console on a public address without a token and TLS.
