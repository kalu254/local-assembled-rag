"""The door's parts on their own: mapping, context, scopes, settings, health, and what the door
must not hold."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import running
from tools_door import context
from tools_door.auth import tools_for
from tools_door.settings import REQUIRED, Settings
from tools_door.tools import lookup_fee

SRC = Path(__file__).resolve().parents[1] / "src"
ENV = {"TOOLS_ISSUER": "http://auth-service:8081", "TOOLS_JWKS_URL": "http://localhost:8088/oauth2/jwks",
       "TOOLS_AUDIENCE": "tool-door", "TOOLS_FACTS_URL": "http://127.0.0.1:8084/",
       "TOOLS_TOKEN_URL": "http://localhost:8088/v1/token", "TOOLS_CLIENT_ID": "tool-door",
       "TOOLS_CLIENT_SECRET": "s3cr3t-value"}


# --- lookup_fee: arguments to the plain API's query (FR-R-08) ---------------------------------


def test_every_argument_maps_one_to_one_and_values_are_not_touched():
    query = lookup_fee.to_query({"service": "  Send to  m-pesa ", "amount_kes": 3000, "account_type": "mula PLUS",
                                 "provider": "Mpsea", "country": "ug"}, "customer")
    assert query == {"service": "  Send to  m-pesa ", "amount": 3000, "account_type": "mula PLUS",
                     "provider": "Mpsea", "country": "ug", "audience": "customer"}


def test_an_argument_that_was_not_said_is_not_sent():
    assert lookup_fee.to_query({"service": "card replacement", "provider": None}, "staff") == {
        "service": "card replacement", "audience": "staff"}


@pytest.mark.parametrize("arguments", [None, {}, {"service": 5}, {"service": "x", "amount_kes": "3000"},
                                       {"service": "x", "amount_kes": True}, {"service": "x", "amount_kes": 1.5},
                                       {"service": "x", "provider": 7}, {"service": "x", "audience": "staff"},
                                       {"service": "x", "as_of": "2020-01-01"}])
def test_arguments_outside_the_schema_are_refused_and_the_value_is_not_echoed(arguments):
    with pytest.raises(lookup_fee.BadArguments) as bad:
        lookup_fee.to_query(arguments, "customer")
    assert "staff" not in str(bad.value) and "2020" not in str(bad.value) and "3000" not in str(bad.value)


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def test_the_schema_gives_the_model_nothing_to_pick_from_and_marks_no_header():
    # Contract §4.4 and FR-R-11.
    for schema in _walk(lookup_fee.INPUT_SCHEMA):
        assert "enum" not in schema and "const" not in schema and "examples" not in schema
        assert "x-mcp-header" not in schema
    assert set(lookup_fee.INPUT_SCHEMA["properties"]) == {"service", "amount_kes", "account_type", "provider", "country"}
    # The context is not something the model can write.
    assert not {"audience", "channel"} & set(lookup_fee.INPUT_SCHEMA["properties"])


# --- context (FR-R-10) ---------------------------------------------------------------------------


def test_an_absent_context_is_a_customer_in_the_deployments_country():
    assert context.read(None, ["tools.public"], "KE") == context.TurnContext("customer", None, "KE")
    assert context.read({"other": 1}, [], "KE").audience == "customer"


def test_the_context_is_read_from_its_one_key():
    meta = {context.CONTEXT_KEY: {"audience": "staff", "channel": "care", "country": "UG"}}
    assert context.read(meta, ["tools.public", "tools.staff"], "KE") == context.TurnContext("staff", "care", "UG")


@pytest.mark.parametrize("raw,scopes,reason", [
    ({"audience": "staff"}, ["tools.public"], "staff_needs_scope"),
    ({"audience": "admin"}, ["tools.public", "tools.staff"], "audience_unknown"),
    ("staff", ["tools.staff"], "context_malformed"),
    ({"audience": "customer", "country": 254}, ["tools.public"], "context_malformed"),
    ({"audience": "customer", "channel": ["app"]}, ["tools.public"], "context_malformed"),
])
def test_a_context_that_cannot_be_honoured_is_refused_with_a_code(raw, scopes, reason):
    with pytest.raises(context.ContextRefused) as refused:
        context.read({context.CONTEXT_KEY: raw}, scopes, "KE")
    assert refused.value.reason == reason


def test_scopes_decide_the_tool_list():
    assert tools_for(["tools.public"]) == ["lookup_fee"]
    assert tools_for(["tools.staff", "tools.public"]) == ["lookup_fee"]
    assert tools_for(["facts.read", "finmate.chat"]) == [] and tools_for([]) == []


# --- settings and /health (FR-R-02) -------------------------------------------------------------


def test_settings_are_read_from_the_environment():
    settings = Settings.from_env(ENV)
    assert settings.facts_url == "http://127.0.0.1:8084" and settings.audience == "tool-door"
    assert settings.facts_scope == "facts.read" and settings.default_country == "KE"
    assert Settings.from_env({**ENV, "TOOLS_ALLOWED_ORIGINS": "https://a.example, https://b.example"}
                             ).allowed_origins == ("https://a.example", "https://b.example")


@pytest.mark.parametrize("name", REQUIRED)
def test_a_missing_setting_refuses_to_start_and_names_it(name):
    with pytest.raises(RuntimeError, match=name):
        Settings.from_env({k: v for k, v in ENV.items() if k != name})
    with pytest.raises(RuntimeError, match=name):
        Settings.from_env({**ENV, name: "  "})


def test_the_process_refuses_to_start_without_its_settings():
    code = "import sys; sys.path.insert(0, %r); import tools_door.main" % str(SRC)
    env = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert done.returncode != 0 and "Refusing to start" in done.stderr


@pytest.mark.anyio
async def test_health_says_what_is_served_and_carries_no_secret(keys):
    async with running(keys) as door, door.http() as http:
        response = await http.get("/health")

    body = response.json()
    assert response.status_code == 200 and body["ok"] is True and body["service"] == "tools"
    assert body["commit"] == "unknown" or re.fullmatch(r"[0-9a-f]{12}", body["commit"])
    assert body["mcp"] == "2.3.0"
    assert body["settings"]["protocol_revision"] == "2026-07-28"
    assert body["settings"]["audience"] == "tool-door" and body["settings"]["issuer"] == "http://auth.test"
    assert "secret" not in response.text.lower() and "door-secret-for-tests" not in response.text


def test_public_settings_never_include_the_secret():
    assert "s3cr3t-value" not in json.dumps(Settings.from_env(ENV).public())


# --- what the door must not hold (contract §4.1, ADR 0010) -----------------------------------------


def test_the_door_holds_no_figure_and_no_name_from_the_tariff():
    """A fee, a band or a wallet's name in this code would be a second copy of a fact. The door
    describes its tool and maps arguments; everything else comes from the facts API."""
    text = "\n".join(path.read_text() for path in sorted(SRC.rglob("*.py")))
    assert not re.search(r"KES\s*\d", text), "a currency amount"
    assert not re.search(r"\d\s*%", text), "a percentage"
    for name in ("M-Pesa", "Mpesa", "Airtel", "T-Kash", "Equitel", "PesaLink", "RTGS", "SWIFT",
                 "Mula Plus", "Mula Everyday", "Mula Business", "MoMo"):
        assert name.lower() not in text.lower(), name


# --- nothing leaves the machine (R-030, ADR 0009 and 0011) ---------------------------------------

CLOUD_SDKS = ["openai", "anthropic", "google.generativeai", "google.genai", "vertexai", "cohere", "mistralai",
              "boto3", "azure.ai.inference", "groq", "together", "replicate", "huggingface_hub", "litellm",
              "langchain", "sentry_sdk", "datadog", "ddtrace"]
TELEMETRY_EXPORTERS = ["opentelemetry.sdk", "opentelemetry.exporter"]


@pytest.mark.parametrize("module", CLOUD_SDKS + TELEMETRY_EXPORTERS)
def test_no_cloud_sdk_and_no_telemetry_exporter_can_be_imported(module):
    try:
        found = importlib.util.find_spec(module)
    except ModuleNotFoundError:
        found = None
    assert found is None, f"{module} is importable from the tool door's environment"


def test_importing_the_door_imports_no_cloud_sdk():
    # A fresh interpreter: the test process may have imported other things.
    code = ("import sys, os; sys.path.insert(0, %r); os.environ.update(%r); import tools_door.main; "
            "print(sorted(m for m in sys.modules if m.split('.')[0] in %r))"
            % (str(SRC), ENV, sorted({m.split(".")[0] for m in CLOUD_SDKS})))
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                          env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.stdout.strip() == "[]"


def test_the_sdk_telemetry_middleware_is_removed():
    from tools_door.server import build_server

    assert build_server(Settings.from_env(ENV), facts=None).middleware == []


def test_mcp_is_pinned_exactly():
    pyproject = (SRC.parent / "pyproject.toml").read_text()
    assert '"mcp (==2.3.0)"' in pyproject


# --- R-034 -----------------------------------------------------------------------------------------


def test_the_doors_tools_are_named_the_same_in_all_three_places():
    """server._TOOLS serves them, auth._TOOLS_BY_SCOPE allows them, tools.NAMES lets them be
    logged. A tool missing from NAMES is logged as "-": safe, and for that reason unnoticed."""
    from tools_door import auth, server, tools

    served = set(server._TOOLS)
    allowed = {name for names in auth._TOOLS_BY_SCOPE.values() for name in names}
    assert served == allowed == set(tools.NAMES)
    assert all(tool.name == name for name, tool in server._TOOLS.items())


def test_the_oracles_conditions_include_means_one_whole_condition():
    """As the oracle's owner reads it (the backend's FeeLookupsOracleTest): the row's conditions
    contain the words as one condition, not as part of one."""
    from tools_door.compare import _as_expected

    expect = {"outcome": "ok", "rows": [{"fee": "KES 150", "conditions_include": "waived at KES 20,000 average balance"}]}

    def answer(*conditions):
        return {"outcome": "ok", "rows": [{"fee": "KES 150", "conditions": list(conditions)}]}

    assert _as_expected(answer("waived at KES 20,000 average balance"), expect)
    assert _as_expected(answer("another condition", "waived at KES 20,000 average balance"), expect)
    assert not _as_expected(answer("not waived at KES 20,000 average balance, ever"), expect)
    assert not _as_expected(answer(), expect)
    assert not _as_expected({"outcome": "ok", "rows": [{"fee": "KES 150"}]}, expect)
