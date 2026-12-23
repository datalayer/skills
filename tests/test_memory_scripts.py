# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Each memory script against a fake runtime, run as the sandbox runs it: a process of its own."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "datalayer_skills" / "skills"
SCRIPTS = {
    "add": SKILLS / "memory_add" / "scripts" / "add.py",
    "search": SKILLS / "memory_search" / "scripts" / "search.py",
    "list": SKILLS / "memory_list" / "scripts" / "list_memories.py",
    "delete": SKILLS / "memory_delete" / "scripts" / "delete.py",
    "delete_all": SKILLS / "memory_delete" / "scripts" / "delete_all.py",
}


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS[script]), *args],
        capture_output=True,
        check=False,
        text=True,
        env=dict(os.environ),
        timeout=60,
    )


def ok(script: str, *args: str) -> dict:
    done = run(script, *args)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_add_keeps_the_words_for_the_runtimes_only_agent(runtime) -> None:
    runtime.agent("default")
    assert ok("add", "--content", "Prefers answers in French") == {
        "agent": "default",
        "added": 1,
        "content": "Prefers answers in French",
    }
    (kept,) = runtime.memories["default"]
    assert kept["content"] == "Prefers answers in French"
    assert kept["metadata"] == {"source": "datalayer-memory-add"}
    # Only the words and their source are sent: no user, no scope.
    method, url, body = runtime.requests[-1]
    assert (method, url) == ("POST", "/api/v1/runtime-agents/default/memory")
    # No session either: the runtime keeps it in the session of the turn.
    assert set(body) == {"content", "metadata"}


def test_search_answers_the_closest_up_to_the_limit(runtime) -> None:
    runtime.agent("default")
    for words in ("likes French", "works in French and English", "uses Python"):
        runtime.keep("default", words)
    found = ok("search", "--query", "french", "--limit", "1")
    assert found["count"] == 1 and found["query"] == "french"
    assert found["memories"][0]["content"] == "likes French"


def test_list_answers_newest_first_with_ids_and_the_total(runtime) -> None:
    runtime.agent("default")
    runtime.keep("default", "first")
    runtime.keep("default", "second")
    listed = ok("list", "--limit", "1")
    assert listed["total"] == 2 and listed["count"] == 1
    assert listed["memories"][0]["content"] == "second"
    assert listed["memories"][0]["id"] == "mem-2"


def test_delete_forgets_one_and_an_unknown_id_is_not_found(runtime) -> None:
    runtime.agent("default")
    runtime.keep("default", "first")
    runtime.keep("default", "second")
    assert ok("delete", "--id", "mem-1")["forgotten"] == 1
    assert [e["content"] for e in runtime.memories["default"]] == ["second"]
    refused = run("delete", "--id", "mem-1")
    assert refused.returncode == 1
    assert "remembers nothing as mem-1" in refused.stderr


def test_delete_all_forgets_only_up_to_the_confirmed_count(runtime) -> None:
    runtime.agent("default")
    for words in ("one", "two", "three"):
        runtime.keep("default", words)
    refused = run("delete_all", "--count", "2")
    assert refused.returncode == 1
    assert "more than the 2 you confirmed" in refused.stderr
    assert len(runtime.memories["default"]) == 3
    assert ok("delete_all", "--count", "3") == {"agent": "default", "forgotten": 3}
    assert runtime.memories["default"] == []


def test_delete_all_needs_the_count(runtime) -> None:
    runtime.agent("default")
    assert run("delete_all").returncode == 2


def test_the_agent_is_named_when_several_run(runtime, monkeypatch) -> None:
    runtime.agent("crawler")
    runtime.agent("writer")
    refused = run("list")
    assert refused.returncode == 1
    assert "Several agents run on this runtime (crawler, writer)" in refused.stderr
    runtime.keep("writer", "a writer's memory")
    assert ok("list", "--agent", "writer")["total"] == 1
    monkeypatch.setenv("AGENT_RUNTIMES_AGENT_ID", "crawler")
    assert ok("list")["agent"] == "crawler"


def test_an_agent_without_durable_memory_says_so(runtime) -> None:
    runtime.agent("default")
    refused = run("add", "--content", "x", "--agent", "elsewhere")
    assert refused.returncode == 1
    assert "has no durable memory" in refused.stderr


def test_a_runtime_that_cannot_keep_memories_says_why(runtime) -> None:
    runtime.agent("default")
    runtime.refusal = "Memories cannot be kept on this runtime: no PostgreSQL is configured."
    refused = run("add", "--content", "x")
    assert refused.returncode == 1
    assert runtime.refusal in refused.stderr


def test_an_unreachable_runtime_is_said(runtime) -> None:
    refused = run("list", "--agent", "default", "--runtime-url", "http://127.0.0.1:9")
    assert refused.returncode == 1
    assert "cannot be reached" in refused.stderr


def test_the_runtime_on_the_loopback_by_default(monkeypatch) -> None:
    monkeypatch.delenv("AGENT_RUNTIMES_URL", raising=False)
    monkeypatch.setenv("AGENT_RUNTIMES_PORT", "9")
    refused = run("list", "--agent", "default")
    assert refused.returncode == 1
    assert "http://127.0.0.1:9 cannot be reached" in refused.stderr


def test_an_answer_that_is_no_object_is_refused_not_an_empty_success(runtime, monkeypatch) -> None:
    """`null` or a list from the runtime is no result: said, with exit code 1."""
    runtime.agent("default")
    real = runtime.answer

    def odd(method, url, body):
        status, answer = real(method, url, body)
        return (status, None) if "/memory" in url else (status, answer)

    monkeypatch.setattr(runtime, "answer", odd)
    for script, args in (
        ("add", ("--agent", "default", "--content", "x")),
        ("search", ("--agent", "default", "--query", "x")),
        ("list", ("--agent", "default")),
        ("delete", ("--agent", "default", "--id", "mem-1")),
    ):
        done = run(script, *args)
        assert done.returncode == 1, (script, done.stdout)
        assert "is not what was asked for" in done.stderr and "Traceback" not in done.stderr


def test_every_script_calls_the_runtimes_memory_routes_and_no_persons_route(runtime) -> None:
    """The routes of a signed-in person (``/api/v1/agents``) refuse a script, which
    sends no token ("Who is calling is not said: send a token."): every script
    finds the runtime's agent and its memory under ``/api/v1/runtime-agents``."""
    runtime.agent("default")
    kept = runtime.keep("default", "likes quince")
    for script, args in (
        ("add", ("--content", "likes pears")),
        ("search", ("--query", "quince")),
        ("list", ()),
        ("delete", ("--id", kept["id"])),
        ("delete_all", ("--count", "5")),
    ):
        done = run(script, *args)
        assert done.returncode == 0, (script, done.stderr)
    asked = [url for _, url, _ in runtime.requests]
    assert asked and all(url.startswith("/api/v1/runtime-agents") for url in asked), asked


def test_a_script_on_a_persons_route_is_refused_as_the_runtime_refuses_it(runtime) -> None:
    """What a script still on the old routes met: said, never read as an empty memory."""
    from conftest import NOT_SAID

    assert runtime.answer("GET", "/api/v1/agents", None) == (401, {"detail": NOT_SAID})
    assert runtime.answer("POST", "/api/v1/agents/default/memory", {"content": "x"})[0] == 401


def test_what_one_session_kept_is_found_from_a_later_one(runtime) -> None:
    """The script names no session, so a later session's search is of every session's."""
    runtime.agent("default")
    ok("add", "--content", "My favourite fruit is quince")
    found = ok("search", "--query", "favourite fruit")
    assert [m["content"] for m in found["memories"]] == ["My favourite fruit is quince"]
    for _, _, body in runtime.requests:
        assert "session" not in (body or {})


HANDLE = "the-handle-of-this-code-run"


def test_a_script_says_which_code_run_it_is_of_and_never_prints_it(runtime, monkeypatch) -> None:
    """The handle the runtime gave the code a turn runs: sent back on every request,
    the search for the runtime's agent included, and in no output."""
    monkeypatch.setenv("AGENT_RUNTIMES_CODE_RUN", HANDLE)
    runtime.agent("default")
    kept = runtime.keep("default", "likes quince")
    for script, args in (
        ("add", ("--content", "likes pears")),
        ("search", ("--query", "quince")),
        ("list", ()),
        ("delete", ("--id", kept["id"])),
        ("delete_all", ("--count", "5")),
    ):
        done = run(script, *args)
        assert done.returncode == 0, (script, done.stderr)
        assert HANDLE not in done.stdout and HANDLE not in done.stderr
    assert runtime.code_runs and set(runtime.code_runs) == {HANDLE}
    # A refusal does not say it either.
    refused = run("add", "--content", "x", "--agent", "elsewhere")
    assert refused.returncode == 1 and HANDLE not in refused.stderr


def test_a_script_run_by_hand_says_no_code_run(runtime) -> None:
    runtime.agent("default")
    ok("list")
    assert set(runtime.code_runs) == {None}


def test_a_redirect_is_not_followed_with_the_code_runs_handle(runtime, monkeypatch) -> None:
    """Another address never sees the handle: the script says where it was sent, and stops."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    seen: list[str | None] = []

    class Elsewhere(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            seen.append(self.headers.get("X-Datalayer-Code-Run"))
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        do_POST = do_DELETE = do_GET

        def log_message(self, *args) -> None:
            pass

    other = ThreadingHTTPServer(("127.0.0.1", 0), Elsewhere)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv("AGENT_RUNTIMES_CODE_RUN", HANDLE)
        runtime.agent("default")
        runtime.redirect_to = f"http://127.0.0.1:{other.server_address[1]}"
        for script, args in (
            ("add", ("--agent", "default", "--content", "x")),
            ("search", ("--agent", "default", "--query", "x")),
            ("list", ()),
            ("delete", ("--agent", "default", "--id", "mem-1")),
            ("delete_all", ("--agent", "default", "--count", "1")),
        ):
            refused = run(script, *args)
            assert refused.returncode == 1, (script, refused.stdout)
            assert "which is not followed" in refused.stderr and "Traceback" not in refused.stderr
            assert HANDLE not in refused.stderr
        assert seen == []
    finally:
        other.shutdown()
        other.server_close()


def test_the_handle_goes_to_the_loopback_and_to_no_other_address(runtime, monkeypatch) -> None:
    """A runtime named at another host is asked without the handle: it is this pod's alone."""
    import importlib.util

    monkeypatch.setenv("AGENT_RUNTIMES_CODE_RUN", HANDLE)
    for script, path in SCRIPTS.items():
        spec = importlib.util.spec_from_file_location(f"loopback_{script}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for url, there in (
            ("http://127.0.0.1:8765/api/v1/runtime-agents", True),
            ("http://127.9.9.9/api/v1/runtime-agents", True),
            ("http://localhost:8765/api/v1/runtime-agents", True),
            ("http://[::1]:8765/api/v1/runtime-agents", True),
            ("https://run1.example/api/v1/runtime-agents", False),
            ("http://10.0.0.7:8765/api/v1/runtime-agents", False),
            ("http://127.0.0.1.example/api/v1/runtime-agents", False),
            ("http://localhost.example/api/v1/runtime-agents", False),
            ("http://169.254.169.254/api/v1/runtime-agents", False),
        ):
            sent: list = []

            class Opener:
                def open(self, request, timeout=0, sent=sent):
                    sent.append(dict(request.header_items()))
                    raise OSError("not sent anywhere")

            monkeypatch.setattr(module.urllib.request, "build_opener", lambda *_: Opener())
            try:
                module.call("GET", url)
            except module.MemoryRefused:
                pass
            [headers] = sent
            said = {name.lower(): value for name, value in headers.items()}
            assert (said.get("x-datalayer-code-run") == HANDLE) is there, (script, url)
            assert there or "x-datalayer-code-run" not in said
