"""Settings, memory, the profile and skill files, and what the host must not hold or import."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from assistant import memory
from assistant.settings import REQUIRED, Settings
from assistant.skill import UnknownProfile, load_profile, load_skill

SRC = Path(__file__).resolve().parents[1] / "src"
ENV = {"ASSIST_API_TOKEN": "api-t0ken-value", "ASSIST_DOOR_URL": "http://127.0.0.1:8002/mcp",
       "ASSIST_TOKEN_URL": "http://localhost:8088/v1/token", "ASSIST_CLIENT_ID": "assistant-host",
       "ASSIST_CLIENT_SECRET": "s3cr3t-value"}


def test_settings_are_read_from_the_environment_with_the_plans_defaults():
    settings = Settings.from_env(ENV)
    assert settings.memory == "B" and settings.max_model_calls == 4 and settings.scope == "tools.public"
    assert settings.model == "qwen2.5:7b-instruct-q8_0" and settings.temperature == 0.0
    over = Settings.from_env({**ENV, "ASSIST_MEMORY": "A", "ASSIST_SEED": "3", "ASSIST_TURN_SECONDS": "20"})
    assert (over.memory, over.seed, over.turn_seconds) == ("A", 3, 20.0)


@pytest.mark.parametrize("name", REQUIRED)
def test_a_missing_setting_refuses_to_start_and_names_it(name):
    with pytest.raises(RuntimeError, match=name):
        Settings.from_env({k: v for k, v in ENV.items() if k != name})


@pytest.mark.parametrize("bad", [{"ASSIST_MEMORY": "C"}, {"ASSIST_MAX_MODEL_CALLS": "0"}, {"ASSIST_TURN_SECONDS": "0"}])
def test_a_setting_that_makes_no_sense_refuses_to_start(bad):
    with pytest.raises(RuntimeError):
        Settings.from_env({**ENV, **bad})


def test_public_settings_never_include_a_secret():
    shown = json.dumps(Settings.from_env(ENV).public())
    assert "s3cr3t-value" not in shown and "api-t0ken-value" not in shown


def test_the_process_refuses_to_start_without_its_settings():
    code = "import sys; sys.path.insert(0, %r); import assistant.main" % str(SRC)
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.returncode != 0 and "Refusing to start" in done.stderr


# --- memory (FR-R-22, FR-R-23) ---------------------------------------------------------------------

PROFILE = load_profile("customer-app")
TALK = [{"role": "user", "content": "one"}, {"role": "assistant", "content": "For 15,000 it is KES 33."},
        {"role": "user", "content": "two"}]


def test_only_user_messages_are_the_customers_words_in_both_arrangements():
    assert memory.said(TALK) == ["one", "two"]


def test_arrangement_b_shows_the_model_the_customers_messages_only():
    [shown] = memory.conversation(TALK, PROFILE, "B", 12)
    assert shown["role"] == "user"
    assert shown["content"].splitlines() == [PROFILE.earlier, "- Customer: one", "", PROFILE.latest, "two"]
    assert "KES 33" not in shown["content"]


def test_arrangement_a_also_shows_the_assistants_earlier_answers():
    [shown] = memory.conversation(TALK, PROFILE, "A", 12)
    assert shown["content"].splitlines() == [PROFILE.earlier, "- Customer: one", "- Assistant: For 15,000 it is KES 33.",
                                             "", PROFILE.latest, "two"]


def test_a_first_message_is_shown_as_it_is():
    assert memory.conversation(TALK[:1], PROFILE, "A", 12) == [{"role": "user", "content": "one"}]


def test_the_new_message_is_always_last_and_set_apart():
    for arrangement in ("A", "B"):
        content = memory.conversation(TALK, PROFILE, arrangement, 12)[0]["content"]
        assert content.endswith(f"{PROFILE.latest}\ntwo")


def test_the_conversation_is_trimmed_to_its_last_messages():
    long = [{"role": "user", "content": str(i)} for i in range(30)]
    content = memory.conversation(long, PROFILE, "B", 4)[0]["content"]
    assert "- Customer: 26" in content and "- Customer: 25" not in content and content.endswith("\n29")


# --- profile and skill (FR-R-18, FR-R-24) ----------------------------------------------------------


def test_the_profile_is_a_versioned_file_that_loads_the_fees_skill():
    profile = load_profile("customer-app")
    assert (profile.version, profile.audience, profile.channel) == ("3", "customer", "app")
    assert [skill.name for skill in profile.skills] == ["fees"]
    assert "lookup_fee" in profile.system_prompt() and len(profile.system_prompt()) < 3500


# --- every sentence the model is shown is the profile's or a skill's (FR-R-18, R-070) ----------------

SHOWN_BEFORE = json.loads((Path(__file__).parent / "shown_at_9af27db.json").read_text())


def test_the_two_sentences_that_set_the_new_message_apart_are_the_profiles():
    assert PROFILE.earlier == "Earlier in this conversation, for context only. Do not look these up again:"
    assert PROFILE.latest == "The customer's new message. This is the one to look up:"
    assert not hasattr(memory, "EARLIER") and not hasattr(memory, "LATEST")


def test_no_module_of_code_holds_a_sentence_the_model_is_shown():
    lines = [PROFILE.earlier, PROFILE.latest,
             *(line for line in PROFILE.system_prompt().splitlines() if line.strip())]
    for path in sorted((SRC / "assistant").rglob("*.py")):
        text = path.read_text()
        for line in lines:
            assert line not in text, f"{path.name} holds a sentence the model is shown"


def _a_copy(tmp_path, monkeypatch, change=None):
    """The profile loaded from a copy of the files, with one of them changed."""
    import shutil

    from assistant import skill as loader

    for folder in ("profiles", "skills"):
        shutil.copytree(SRC / "assistant" / folder, tmp_path / folder, dirs_exist_ok=True)
    if change:
        path = tmp_path / "profiles" / "customer-app.md"
        text = path.read_text()
        assert change[0] in text
        path.write_text(text.replace(change[0], change[1]))
    monkeypatch.setattr(loader, "_HERE", tmp_path)
    loader.load_profile.cache_clear()
    loader.load_skill.cache_clear()
    try:
        return loader.load_profile("customer-app")
    finally:
        loader.load_profile.cache_clear()
        loader.load_skill.cache_clear()


@pytest.mark.parametrize("which", ["earlier", "latest"])
def test_the_digest_changes_when_either_sentence_changes(which, tmp_path, monkeypatch):
    same = _a_copy(tmp_path / "same", monkeypatch)
    assert same.digest == PROFILE.digest
    sentence = getattr(PROFILE, which)
    changed = _a_copy(tmp_path / "changed", monkeypatch, (sentence, sentence.replace("message", "massage")
                                                          if which == "latest" else sentence.replace("only", "alone")))
    assert getattr(changed, which) != sentence and changed.digest != PROFILE.digest


@pytest.mark.parametrize("which", ["earlier", "latest"])
def test_a_profile_without_one_of_the_two_sentences_does_not_load(which, tmp_path, monkeypatch):
    from assistant.skill import BadProfile

    with pytest.raises(BadProfile, match=which):
        _a_copy(tmp_path, monkeypatch, (f"\n{which}: ", f"\nx-{which}: "))


@pytest.mark.parametrize("arrangement", ["A", "B"])
def test_the_model_is_shown_byte_for_byte_what_it_was_shown_at_9af27db(arrangement):
    system = {"role": "system", "content": PROFILE.system_prompt()}
    now = [system, *memory.conversation(SHOWN_BEFORE["conversation"], PROFILE, arrangement, 12)]
    assert json.dumps(now, ensure_ascii=False).encode() == json.dumps(SHOWN_BEFORE[arrangement],
                                                                      ensure_ascii=False).encode()
    first = [system, *memory.conversation(SHOWN_BEFORE["conversation"][:1], PROFILE, arrangement, 12)]
    assert first == SHOWN_BEFORE["first_message"]


async def _shown_by_the_loop(arrangement):
    from tests.conftest import FakeDoor, ScriptedModel, call, reply, run

    model = ScriptedModel([reply("", call(service="send to M-Pesa", amount_kes=80000))])
    await run(SHOWN_BEFORE["conversation"], model, FakeDoor(default="not_available"), memory=arrangement)
    return model.seen[0]["messages"]


@pytest.mark.anyio
@pytest.mark.parametrize("arrangement", ["A", "B"])
async def test_the_loop_shows_the_model_exactly_that_and_nothing_more(arrangement):
    assert await _shown_by_the_loop(arrangement) == SHOWN_BEFORE[arrangement]


def test_the_profiles_version_went_up_and_its_digest_changed():
    assert SHOWN_BEFORE["profile"] == {"version": "2", "digest": "11cd483cb242"}
    assert PROFILE.version == "3" and PROFILE.digest != SHOWN_BEFORE["profile"]["digest"]


def test_a_skill_is_a_folder_with_its_instructions_tools_sentences_and_questions():
    skill = load_skill("fees")
    folder = SRC / "assistant" / "skills" / "fees"
    assert skill.tools == ("lookup_fee",) and skill.version == "2"
    assert {p.name for p in folder.iterdir()} >= {"SKILL.md", "skill.json", "sentences.json", "QUESTIONS.md"}
    assert (skill.currency, skill.minor_units) == ("KES", 100)


@pytest.mark.parametrize("name", ["care-console", "", "../customer-app", "customer app", "CUSTOMER-APP.md"])
def test_an_unknown_profile_is_refused(name):
    with pytest.raises(UnknownProfile):
        load_profile(name)


# --- nothing leaves the machine (FR-R-25, ADR 0009 and 0011) ---------------------------------------

CLOUD_SDKS = ["openai", "anthropic", "google.generativeai", "google.genai", "vertexai", "cohere", "mistralai",
              "boto3", "azure.ai.inference", "groq", "together", "replicate", "huggingface_hub", "litellm",
              "langchain", "sentry_sdk", "datadog", "ddtrace", "ollama"]
TELEMETRY_EXPORTERS = ["opentelemetry.sdk", "opentelemetry.exporter"]


@pytest.mark.parametrize("module", CLOUD_SDKS + TELEMETRY_EXPORTERS)
def test_no_cloud_sdk_and_no_telemetry_exporter_can_be_imported(module):
    try:
        found = importlib.util.find_spec(module)
    except ModuleNotFoundError:
        found = None
    assert found is None, f"{module} is importable from the host's environment"


def test_importing_the_host_imports_no_cloud_sdk():
    code = ("import sys, os; sys.path.insert(0, %r); os.environ.update(%r); import assistant.main; "
            "print(sorted(m for m in sys.modules if m.split('.')[0] in %r))"
            % (str(SRC), ENV, sorted({m.split(".")[0] for m in CLOUD_SDKS})))
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                          env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.stdout.strip() == "[]"


def test_the_host_has_no_in_process_shortcut_to_the_facts_or_the_knowledge_service():
    """FR-R-17: every tool is reached through the door. The host's code names neither service's
    address or path, and imports neither app."""
    text = "\n".join(path.read_text() for path in sorted((SRC / "assistant").rglob("*.py")))
    for forbidden in ("/v1/facts", "8084", "8001", "/query", "/search", "tools_door", "import rag", "from rag"):
        assert forbidden not in text, forbidden


def test_mcp_is_pinned_exactly():
    assert '"mcp (==2.3.0)"' in (SRC.parent / "pyproject.toml").read_text()


# --- the live commands (R-062) ---------------------------------------------------------------------


def test_the_live_commands_read_no_held_out_set():
    from assistant import live

    for name in live.HELD_OUT:
        with pytest.raises(AssertionError, match="held-out"):
            live._read(name)
    text = (SRC / "assistant" / "live.py").read_text()
    assert text.count("_read(") == 3                      # its definition, and the two sets it may read
    assert '_read("words_calibration_v1.json")' in text and '_read("dev_conversations_v1.json")' in text


def test_what_the_customer_got_is_told_from_the_services_shown():
    from assistant import live

    def fee(title):
        return {"type": "block", "block": {"type": "fee", "title": title, "rows": [{"label": None, "fee": "Free"}]}}

    done = {"type": "completed", "outcome": "answered", "stats": {}}
    about = ["Card replacement"]
    assert live.customer_got([fee("Card replacement (lost, stolen or damaged)"), done], about) == live.GOT[0]
    assert live.customer_got([fee("Card replacement (lost, stolen or damaged)"), fee("Virtual debit card"), done],
                             about) == live.GOT[1]
    assert live.customer_got([fee("Virtual debit card"), done], about) == "rows of other services only"
    assert live.customer_got([{"type": "completed", "outcome": "not_listed"}], about) == "told it is not in the tariff"
    assert live.customer_got([{"type": "completed", "outcome": "refused"}], about) == "the host's sentence, no lookup"
    assert live.customer_got([{"type": "failed", "reason": "receipts"}], about) == "the turn failed"


def test_exactly_the_gold_rows_knows_a_split_cell():
    from assistant import live

    def shown(*rows):
        return [{"type": "block", "block": {"type": "fee", "title": "PesaLink to another bank",
                                            "rows": [{"label": "x", "fee": fee} for fee in rows]}}]

    gold = [{"service": "PesaLink to another bank", "fee": "KES 50 (free on Mula Plus)"}]
    assert live.exactly_gold(shown("KES 50", "Free"), gold)
    assert not live.exactly_gold(shown("KES 50"), gold) and not live.exactly_gold(shown("KES 50", "Free", "KES 300"), gold)


# --- which arrangement decides (FR-R-38, R-075) ----------------------------------------------------


class _StubLive:
    """Shows the service asked about with the customer's messages only, and another's otherwise."""

    def __init__(self, memory):
        self.settings = Settings.from_env({**ENV, "ASSIST_MEMORY": memory})
        self.profile = PROFILE

    async def turn(self, messages, correlation, memory=None):
        title = "Card replacement" if memory == "B" else "Virtual debit card"
        events = [{"type": "block", "block": {"type": "fee", "title": title, "rows": [{"label": None, "fee": "Free"}]}},
                  {"type": "completed", "outcome": "answered", "text": f"{title}: Free.", "stats": {"model_calls": 1}}]
        return events, [{"arguments": {"service": "x"}, "outcome": "ok", "rows": []}], 0.5


@pytest.mark.anyio
@pytest.mark.parametrize("runs_in,result", [("B", 0), ("A", 1)])
async def test_the_development_conversations_decide_on_the_arrangement_the_host_runs_in(runs_in, result, monkeypatch,
                                                                                       capsys):
    from assistant import live

    made_up = {"items": [{"id": "X-01", "turns": [{"user": "a made-up turn", "about": ["Card replacement"]}]}]}
    written = {}
    monkeypatch.setattr(live, "_read", lambda name: made_up)
    monkeypatch.setattr(live, "_write", lambda name, lv, what, body: written.update(name=name, **body)
                        or live.EVAL / "results" / "x.json")

    assert await live.conversations(_StubLive(runs_in)) == result
    assert written["name"] == "conversations-dev" and written["decides"] == runs_in
    assert written["off"] == {"B": 0, "A": 1}, "both are run and recorded, whichever decides"
    assert set(written["arrangements"]) == {"A", "B"}
    turn = written["arrangements"]["A"][0]["turns"][0]
    assert turn["shown_for_another_question"] == ["Virtual debit card"] and turn["lookups"] and turn["shown"]
    printed = capsys.readouterr().out
    assert f"decides, memory {runs_in}" in printed and printed.index("THIS DECIDES") < printed.index("does not decide")


@pytest.mark.anyio
async def test_a_prose_line_in_a_live_turn_is_never_ok(monkeypatch):
    from assistant import live

    class Wrote(_StubLive):
        async def turn(self, messages, correlation, memory=None):
            events, calls, took = await super().turn(messages, correlation, "B")
            return [events[0], {"type": "prose", "text": "x"}, events[1]], calls, took

    made_up = {"items": [{"id": "X-01", "turns": [{"user": "a made-up turn", "about": ["Card replacement"]}]}]}
    monkeypatch.setattr(live, "_read", lambda name: made_up)
    monkeypatch.setattr(live, "_write", lambda *a, **k: live.EVAL / "results" / "x.json")
    assert await live.conversations(Wrote("B")) == 1
