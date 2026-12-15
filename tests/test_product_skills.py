# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The products' skills (Agent Ready, Agent Server, Agent Studio): procedures an agent follows
with the `agent` CLI, instructions alone, and `python -m datalayer_skills` that installs them."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from agent_skills import AgentSkill

from datalayer_skills.__main__ import install, main, skills

SKILLS = Path(__file__).resolve().parents[1] / "datalayer_skills" / "skills"

#: Each product skill: its module, and the commands its procedure cannot do without.
PRODUCT = {
    "datalayer-agent-ready": (
        "agent_ready",
        [
            "agent ready audit <url> --json",
            "agent ready fix <url>",
            "agent ready generate-files <url> --out <folder>",
            "agent ready journey <url> --json",
            "--min-score",
        ],
    ),
    "datalayer-agent-evaluations": (
        "agent_evaluations",
        [
            "agent ready run agents",
            'agent ready run "<goal>" --domain <site> --json',
            "agent ready run set create",
            "agent ready run bundle --site <site>",
        ],
    ),
    "datalayer-agent-server": (
        "agent_server",
        [
            "agent server site check --config agent-server.yaml",
            "agent server proxy --config agent-server.yaml",
            "AgentServerMiddleware",
            "_datalayer-site.<host>",
            "DATALAYER_AGENT_SERVER_KEY",
            "/api/ai-agents/v1/server",
        ],
    ),
    "datalayer-agent-governance": (
        "agent_governance",
        [
            "agent permissions tools",
            "agent permissions set <tool> <decision>",
            "agent approvals ls",
            "agent approvals approve <id>",
            "agent approvals reject <id>",
            "agent mcp audit",
            "/receipts/verify",
        ],
    ),
    "datalayer-agent-operate": (
        "agent_operate",
        [
            "agent specs init <id>",
            "agent specs validate <file>",
            "agent specs push <file> --agent <id>",
            "agent specs deploy <id>",
            'agent --spec <id> --prompt "<message>"',
            "agent runtimes create --agent <id> --wait --json",
            'agent runtimes say <uid> "<message>"',
            "agent runtimes pause <uid>",
            "agent runtimes resume <uid>",
            "agent runtimes delete <uid>",
            "agent sessions ls",
            "<agent>:<session>",
            "always-on",
        ],
    ),
}


def _text(module: str) -> str:
    return (SKILLS / module / "SKILL.md").read_text()


@pytest.mark.parametrize("name", sorted(PRODUCT))
def test_the_skill_is_a_procedure_with_its_commands(name: str) -> None:
    module, commands = PRODUCT[name]
    skill = AgentSkill.from_module(f"datalayer_skills.skills.{module}")
    assert skill.name == name
    assert not (SKILLS / module / "scripts").exists()  # instructions alone
    text = _text(module)
    for command in commands:
        assert command in text, (name, command)
    assert "\n## Never\n" in text, name
    assert re.search(r"^1\. ", text, re.MULTILINE), name  # numbered steps


@pytest.mark.parametrize("name", sorted(PRODUCT))
def test_the_skill_holds_no_secret_no_inner_host_and_today_s_words(name: str) -> None:
    text = _text(PRODUCT[name][0])
    # No key, token or site key written out; no cluster's own host; no private plan.
    assert not re.search(r"dlsk_[A-Za-z0-9]|sk-[A-Za-z0-9]{8}|Bearer [A-Za-z0-9._-]{16}", text)
    assert not re.search(r"\b(?:r1|prod1|run1|core1)\.datalayer\.run\b", text)
    assert not re.search(r"\bplans/|\b[A-Z]{1,3}-\d{2}\b", text)
    # The platform's words: always-on, never kept; an agent, never an application.
    assert not re.search(r"\bkept agent|\bkeep-alive\b|\bapplications?\b(?!/)", text, re.IGNORECASE)
    assert "info@datalayer" not in text
    # A person's decisions stay the person's.
    assert "Required Environment Variables" in text and "- None required" in text


def test_support_requests_go_to_the_support_address() -> None:
    assert "support@datalayer.ai" in _text("agent_operate")


def test_the_module_lists_shows_and_installs(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    known = skills()
    assert set(PRODUCT) <= set(known) and "datalayer-whoami" in known

    assert main(["ls"]) == 0
    listed = capsys.readouterr().out
    assert "datalayer-agent-ready\n    Make a website ready for AI agents" in listed

    assert main(["show", "datalayer-agent-server"]) == 0
    assert capsys.readouterr().out == _text("agent_server")
    assert main(["show", "nothing-like-it"]) == 2

    folder = tmp_path / ".claude" / "skills"
    assert main(["install", "datalayer-agent-ready", "video", "--dir", str(folder)]) == 0
    assert (folder / "datalayer-agent-ready" / "SKILL.md").read_text() == _text("agent_ready")
    assert (folder / "video" / "scripts" / "zoom_video.py").is_file()
    assert not list(folder.rglob("__init__.py")) and not list(folder.rglob("__pycache__"))

    # A skill already there is left as it is, unless --force.
    (folder / "datalayer-agent-ready" / "SKILL.md").write_text("mine")
    assert install(["datalayer-agent-ready"], folder) == []
    assert (folder / "datalayer-agent-ready" / "SKILL.md").read_text() == "mine"
    assert install(["datalayer-agent-ready"], folder, force=True) == [
        folder / "datalayer-agent-ready"
    ]
    assert (folder / "datalayer-agent-ready" / "SKILL.md").read_text() == _text("agent_ready")

    # With no name, every skill is installed.
    everything = tmp_path / "all" / ".claude" / "skills"
    assert main(["install", "--dir", str(everything)]) == 0
    assert {path.name for path in everything.iterdir()} == set(known)
    assert all((everything / name / "SKILL.md").is_file() for name in known)

    assert main(["install", "nothing-like-it", "--dir", str(folder)]) == 2
    assert "No skill is named nothing-like-it" in capsys.readouterr().err
