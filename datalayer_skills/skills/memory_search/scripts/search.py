# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Search the person's memory of this agent.

Calls the agent runtime's ``POST /api/v1/runtime-agents/{agent}/memory/search``,
which searches what the agent remembers of the person the session is of, in
every session of theirs (what was kept in an earlier session is found from a
later one), and answers the closest memories first.

Usage:
    python search.py --query "language" [--limit 10] [--agent NAME] [--runtime-url URL]
"""

from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

# ---- The runtime's memory API (the same block in every memory script) ----
#
# A skill script is sent to the sandbox as its own source and run there, so
# it imports nothing of this package: this block is repeated in each script,
# and a test holds the copies identical.

API = "/api/v1/runtime-agents"

#: Which code run this script is of: the handle the runtime gives the code a
#: turn runs, in this variable, and takes back in this header. It is how the
#: runtime knows whose turn asks — its session, its person — and it is nobody's
#: once that run has ended. No credential: it is never printed, and it is sent
#: to the runtime on this machine's loopback and to no other address.
CODE_RUN_ENV = "AGENT_RUNTIMES_CODE_RUN"
CODE_RUN_HEADER = "X-Datalayer-Code-Run"


class MemoryRefused(Exception):
    """What the runtime answered instead of the memory, in its sentence."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The runtime is asked where it is: a redirect elsewhere is not followed."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urllib.parse.urlsplit(newurl).netloc or "another address"
        raise MemoryRefused(
            f"The agent runtime answered with a redirect to {host} ({code}), which is not followed."
        )


def on_the_loopback(url: str) -> bool:
    """Whether a URL's host is this machine itself: localhost, 127.0.0.0/8 or ::1."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def runtime_url(explicit: str = "") -> str:
    """The agent runtime's URL: given, AGENT_RUNTIMES_URL, else its port on the loopback."""
    url = (explicit or os.environ.get("AGENT_RUNTIMES_URL", "")).strip()
    if not url:
        port = os.environ.get("AGENT_RUNTIMES_PORT", "").strip() or "8765"
        url = f"http://127.0.0.1:{port}"
    return url.rstrip("/")


def call(method: str, url: str, body: dict | None = None) -> dict:
    """One request to the runtime, never through a proxy: it runs in this pod."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    code_run = os.environ.get(CODE_RUN_ENV, "").strip()
    if code_run and on_the_loopback(url):
        headers[CODE_RUN_HEADER] = code_run
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    where = url.split("/api/")[0]
    try:
        with opener.open(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        try:
            raw = error.read()
        except (OSError, http.client.HTTPException):
            raw = b""
        try:
            detail = json.loads(raw or b"{}").get("detail") or ""
        except (ValueError, AttributeError):
            detail = raw.decode(errors="replace").strip()
        if not isinstance(detail, str):
            detail = json.dumps(detail)
        raise MemoryRefused(detail or f"The runtime answered {error.code}.") from error
    except urllib.error.URLError as error:
        raise MemoryRefused(
            f"The agent runtime at {where} cannot be reached: {error.reason}."
        ) from error
    except (OSError, http.client.HTTPException) as error:
        # A timeout, a dropped connection, an answer cut short: what was asked
        # may have been done all the same.
        raise MemoryRefused(
            f"The connection to the agent runtime at {where} ended before its answer "
            f"({type(error).__name__}): check the memory before doing it again."
        ) from error
    try:
        answer = json.loads(raw or b"{}")
    except ValueError as error:
        raise MemoryRefused(f"The answer of the agent runtime at {where} is not JSON.") from error
    if not isinstance(answer, dict):
        raise MemoryRefused(
            f"The answer of the agent runtime at {where} is not what was asked for: "
            "check the memory before doing it again."
        )
    return answer


def agent_name(base: str, explicit: str = "") -> str:
    """The agent whose memory this is: given, AGENT_RUNTIMES_AGENT_ID, else the runtime's only agent."""
    name = (explicit or os.environ.get("AGENT_RUNTIMES_AGENT_ID", "")).strip()
    if name:
        return name
    agents = call("GET", f"{base}{API}").get("agents") or []
    ids = [str(agent.get("id")) for agent in agents if isinstance(agent, dict) and agent.get("id")]
    if len(ids) == 1:
        return ids[0]
    if not ids:
        raise MemoryRefused("No agent runs on this runtime: there is no memory to reach.")
    raise MemoryRefused(
        f"Several agents run on this runtime ({', '.join(sorted(ids))}): say which with --agent."
    )


def memory_url(base: str, agent: str, suffix: str = "") -> str:
    """The URL of the agent's memory, or of what is under it."""
    return f"{base}{API}/{urllib.parse.quote(agent, safe='')}/memory{suffix}"


def common_arguments(parser: argparse.ArgumentParser) -> None:
    """The runtime and the agent, both found on their own when not given."""
    parser.add_argument(
        "--agent",
        default="",
        help="The agent's name on the runtime (default: $AGENT_RUNTIMES_AGENT_ID, else its only agent)",
    )
    parser.add_argument(
        "--runtime-url",
        "--runtime_url",
        dest="runtime_url",
        default="",
        help="The agent runtime (default: $AGENT_RUNTIMES_URL, else http://127.0.0.1:8765)",
    )


def run(main) -> None:
    """Run ``main``, printing its JSON; a refusal is said on stderr with exit code 1."""
    try:
        print(json.dumps(main(), indent=2, default=str))
    except MemoryRefused as refusal:
        print(f"Error: {refusal}", file=sys.stderr)
        sys.exit(1)


# ---- End of the runtime's memory API ----


def main() -> dict:
    parser = argparse.ArgumentParser(description="Search the agent's memory of the person")
    parser.add_argument("--query", required=True, help="What to look for")
    parser.add_argument("--limit", type=int, default=10, help="At most this many (default 10)")
    common_arguments(parser)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit is at least 1")
    base = runtime_url(args.runtime_url)
    agent = agent_name(base, args.agent)
    found = call("POST", memory_url(base, agent, "/search"), {"query": args.query})
    results = (found.get("results") or [])[: args.limit]
    return {"agent": agent, "query": args.query, "count": len(results), "memories": results}


if __name__ == "__main__":
    run(main)
