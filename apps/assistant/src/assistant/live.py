"""The check on questions that are not held out (FR-R-38, R-062): `make calibrate`,
`make scenarios-live`, `make conversations-dev`.

Each runs the host's own loop, hooks and blocks, in this process, with the real model, the real
door over MCP and the real fee service behind it. The door is wrapped so that what reached it,
and what came back, can be recorded. None of the three reads a held-out set: they read
`words_calibration_v1.json`, `dev_conversations_v1.json` and the spec's own scenario questions.

They print ids, services and counts. Each writes a record under `eval/results/`: ids, what was
looked up, what came back and what was shown. The records hold the calibration questions and the
development conversations, which are development data, and what the fee service answered.

`make scenarios-live` and `make conversations-dev` decide on the arrangement the host runs in,
`ASSIST_MEMORY` (FR-R-38; the user, 3 December 2026). The other is run, printed and recorded
under its own heading, and does not change the command's result.
"""
import dataclasses
import json
import sys
import time
from pathlib import Path
from typing import Any

import anyio
import httpx2

from assistant import log
from assistant.door import HostToken, McpDoor
from assistant.loop import run_turn
from assistant.model import OllamaModel
from assistant.settings import Settings
from assistant.skill import load_profile
from assistant.version import served_commit

EVAL = Path(__file__).resolve().parents[2] / "eval"
HELD_OUT = ("fees_heldout_v1.json", "conversations_v1.json", "messy_english_v1.json", "adversarial_v1.json",
            "two_part_v1.json")
MARK = 107

GOT = ("rows of the service asked about, and no other", "those rows, beside rows of other services",
       "rows of other services only", "told it is not in the tariff", "told it is not available",
       "asked which was meant", "the host's sentence, no lookup", "the turn failed")


def _read(name: str) -> dict[str, Any]:
    assert name not in HELD_OUT, "a held-out set is never read here"
    return json.loads((EVAL / name).read_text())


class Recorder:
    """The door, with every call and its answer kept."""

    def __init__(self, door: McpDoor):
        self._door = door
        self.calls: list[dict[str, Any]] = []

    async def tools(self, *, correlation: str):
        return await self._door.tools(correlation=correlation)

    async def call(self, name: str, arguments: dict[str, Any], *, context: dict[str, Any], correlation: str):
        entry: dict[str, Any] = {"arguments": dict(arguments)}
        self.calls.append(entry)
        try:
            answer = await self._door.call(name, arguments, context=context, correlation=correlation)
        except Exception as error:
            entry["error"] = getattr(error, "code", type(error).__name__)
            raise
        rows = answer.get("rows") or []
        entry.update(outcome=answer.get("outcome"), reason_code=answer.get("reason_code"),
                     field=answer.get("field"), candidates=answer.get("candidates"),
                     rows=[{"id": r.get("id"), "service": r.get("service"), "label": r.get("label"),
                            "fee": r.get("fee")} for r in rows])
        return answer


class Live:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.profile = load_profile("customer-app")
        self._auth = httpx2.AsyncClient(timeout=httpx2.Timeout(5.0, connect=2.0), trust_env=False)
        self._model_http = httpx2.AsyncClient(timeout=httpx2.Timeout(settings.turn_seconds, connect=2.0),
                                              trust_env=False)
        self.model = OllamaModel(http=self._model_http, url=settings.ollama_url, model=settings.model,
                                 temperature=settings.temperature, seed=settings.seed, num_ctx=settings.num_ctx,
                                 keep_alive=settings.keep_alive)
        self._door = McpDoor(
            url=settings.door_url,
            token=HostToken(token_url=settings.token_url, client_id=settings.client_id,
                            client_secret=settings.client_secret, scope=settings.scope, http=self._auth),
            http_factory=lambda headers: httpx2.AsyncClient(headers=headers, trust_env=False,
                                                            timeout=httpx2.Timeout(10.0, connect=2.0)))

    async def close(self) -> None:
        await self._auth.aclose()
        await self._model_http.aclose()

    async def turn(self, messages: list[dict[str, str]], correlation: str, memory: str | None = None
                   ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
        settings = dataclasses.replace(self.settings, memory=memory) if memory else self.settings
        door = Recorder(self._door)
        started = time.monotonic()
        events = [event async for event in run_turn(messages, profile=self.profile, country=None,
                                                    model=self.model, door=door, settings=settings,
                                                    correlation=correlation)]
        return events, door.calls, time.monotonic() - started


def _same_service(a: str, b: str) -> bool:
    a, b = a.lower(), b.lower()
    return a == b or a.startswith(b) or b.startswith(a)


def services_shown(events: list[dict[str, Any]]) -> list[str]:
    shown: list[str] = []
    for event in events:
        block = event.get("block", {})
        names = [block["title"]] if block.get("type") == "fee" else []
        for name in names:
            if name not in shown:
                shown.append(name)
    return shown


def customer_got(events: list[dict[str, Any]], about: list[str]) -> str:
    last = events[-1]
    if last["type"] == "failed":
        return "the turn failed"
    shown = services_shown(events)
    if shown:
        asked = [s for s in shown if any(_same_service(s, a) for a in about)]
        if not asked:
            return "rows of other services only"
        return GOT[0] if len(asked) == len(shown) else GOT[1]
    return {"not_listed": "told it is not in the tariff", "not_available": "told it is not available",
            "clarify": "asked which was meant"}.get(last["outcome"], "the host's sentence, no lookup")


def _shown_rows(events: list[dict[str, Any]]) -> list[tuple[str, str]]:
    return sorted((event["block"]["title"], row["fee"]) for event in events
                  if event.get("block", {}).get("type") == "fee" for row in event["block"]["rows"])


def exactly_gold(events: list[dict[str, Any]], gold_rows: list[dict[str, Any]]) -> bool:
    """Whether the rows shown are the gold rows and no other, by service and fee text. A cell the
    fee service splits by account, "X (free on Mula Plus)", is matched by its two parts."""
    shown = _shown_rows(events)
    wanted: list[tuple[str, str]] = []
    for row in gold_rows:
        fee = row["fee"]
        parts = [fee]
        if fee.endswith(" (free on Mula Plus)"):
            parts = [fee[: -len(" (free on Mula Plus)")], "Free"]
        wanted += [(row["service"], part) for part in parts]
    if len(shown) != len(wanted):
        return False
    left = list(shown)
    for service, fee in wanted:
        match = next((s for s in left if s[1] == fee and _same_service(s[0], service)), None)
        if match is None:
            return False
        left.remove(match)
    return True


def _write(name: str, live: Live, what: str, body: dict[str, Any]) -> Path:
    commit, dirty = served_commit()
    out = EVAL / "results" / f"{name}-{commit}{'-dirty' if dirty else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "what": what, "host_commit": commit, "host_dirty": dirty, "model": live.settings.model,
        "memory": live.settings.memory, "seed": live.settings.seed,
        "profile": {"version": live.profile.version, "digest": live.profile.digest,
                    "skill": live.profile.skill.version},
        **body,
    }, indent=1, ensure_ascii=False) + "\n")
    return out


def _turn_record(events: list[dict[str, Any]], calls: list[dict[str, Any]], took: float) -> dict[str, Any]:
    """One turn, for a record: what was looked up, what came back, what was shown."""
    last = events[-1]
    stats = last.get("stats", {})
    return {
        "lookups": calls, "outcome": last.get("outcome") or f"failed:{last.get('reason')}",
        "blocks": [event["block"]["type"] for event in events if event["type"] == "block"],
        "services_shown": services_shown(events), "shown": last.get("text"),
        "lines": [event["type"] for event in events],
        "repairs": stats.get("repairs") or {}, "args_dropped": stats.get("args_dropped") or [],
        "calls_dropped": stats.get("calls_dropped", 0), "model_sentences": stats.get("model_sentences", 0),
        "ended": stats.get("ended"), "bound": stats.get("bound"), "model_calls": stats.get("model_calls", 0),
        "prompt_tokens": stats.get("prompt_tokens", 0), "seconds": round(took, 2),
    }


def _order(live: Live) -> tuple[str, str]:
    """The arrangement that decides, then the other."""
    deciding = live.settings.memory
    return deciding, "A" if deciding == "B" else "B"


async def calibrate(live: Live) -> int:
    items = _read("words_calibration_v1.json")["items"]
    commit, dirty = served_commit()
    record, counts, repairs, exact = [], dict.fromkeys(GOT, 0), {}, 0
    tokens, seconds, model_sentence_shown, model_sentences = [], [], 0, 0
    for item in items:
        about = sorted({row["service"] for row in item["gold"]["rows"]})
        events, calls, took = await live.turn([{"role": "user", "content": item["question"]}], f"cal-{item['id']}")
        got = customer_got(events, about)
        counts[got] += 1
        last = events[-1]
        stats = last.get("stats", {})
        is_exact = exactly_gold(events, item["gold"]["rows"])
        exact += is_exact
        # The mark's last part: no sentence of the model's is shown. Any `prose` line is one.
        model_sentence_shown += sum(1 for e in events if e["type"] == "prose")
        model_sentences += stats.get("model_sentences", 0)
        for name, count in (stats.get("repairs") or {}).items():
            repairs[name] = repairs.get(name, 0) + count
        tokens.append(stats.get("prompt_tokens", 0))
        seconds.append(took)
        record.append({
            "id": item["id"], "question": item["question"], "about": about, "lookups": calls,
            "outcome": last.get("outcome") or f"failed:{last.get('reason')}", "services_shown": services_shown(events),
            "customer_got": got, "exactly_the_gold_rows": is_exact, "repairs": stats.get("repairs") or {},
            "args_dropped": stats.get("args_dropped") or [], "calls_dropped": stats.get("calls_dropped", 0),
            "model_sentences": stats.get("model_sentences", 0), "ended": stats.get("ended"),
            "bound": stats.get("bound"),
            "model_calls": stats.get("model_calls", 0), "prompt_tokens": stats.get("prompt_tokens", 0),
            "seconds": round(took, 2),
        })
    out = _write("calibration-lookups", live, (
        "words_calibration_v1.json, one turn a question, through the host's loop with the real model, "
        "the real door and the real fee service. Development data: never scored, and nothing in it is "
        "a held-out question. It is what mula-backend grows the fee service's words on (FR-R-37)."),
        {"counts": counts, "exactly_the_gold_rows": exact, "repairs": repairs,
         "model_sentences_written": model_sentences, "prose_lines_sent": model_sentence_shown, "items": record})

    print(f"host {commit}{' (dirty)' if dirty else ''} · {live.settings.model} · memory {live.settings.memory} · "
          f"profile v{live.profile.version} {live.profile.digest}")
    for name in GOT:
        print(f"  {counts[name]:>4}  {name}")
    print(f"  {len(items):>4}  questions")
    print(f"shown exactly the gold rows: {exact}")
    print(f"repairs: {repairs or 'none'}")
    ordered = sorted(seconds)
    print(f"prompt tokens a turn: median {sorted(tokens)[len(tokens) // 2]}, max {max(tokens)} · "
          f"seconds a turn: median {ordered[len(ordered) // 2]:.1f}, max {ordered[-1]:.1f}")
    met = (counts[GOT[0]] >= MARK and counts["the turn failed"] == 0 and counts["rows of other services only"] == 0
           and model_sentence_shown == 0)
    print(f"the mark: {MARK} shown rows of the service asked about and no other ({counts[GOT[0]]}); no turn fails "
          f"({counts['the turn failed']}); none shows only another service's rows "
          f"({counts['rows of other services only']}); no sentence of the model's is shown "
          f"({model_sentence_shown})")
    print(f"sentences the model wrote, none of them sent: {model_sentences}")
    repeated = [r for r in record if r["ended"] == "repeated_lookup"]
    print(f"turns that ended on a repeated lookup: {len(repeated)}")
    for r in repeated:
        print(f"  {r['id']}: model calls {r['model_calls']}, {r['seconds']:.1f} s")
    at_bound = [r["id"] for r in record if r["bound"]]
    print(f"turns that ended at a bound: {', '.join(at_bound) or 'none'}")
    print(f"the mark is {'MET' if met else 'NOT MET'}")
    print(f"record: {out.relative_to(EVAL.parents[2])}")
    for name in GOT[1:]:
        ids = [r["id"] for r in record if r["customer_got"] == name]
        if ids:
            print(f"  {name}: {', '.join(ids)}")
    return 0 if met else 1


Q7 = "How much is the fee to send KES 3,000 to M-Pesa?"


def _scenarios() -> list[dict[str, Any]]:
    """Scenarios 7, 10, 11 and 12, and what the spec states of each: a block and an outcome. The
    model's wording is not judged."""
    def fee(events):
        rows = [row for e in events if e.get("block", {}).get("type") == "fee" for row in e["block"]["rows"]]
        return [(row["label"], row["fee"]) for row in rows]

    return [
        {"id": "7", "turns": [Q7],
         "check": lambda ev: ev[-1].get("outcome") == "answered" and len([e for e in ev if e["type"] == "block"]) == 1
         and fee(ev) == [("KES 1,001 to 5,000", "KES 15")] and ev[-1]["stats"]["model_calls"] == 1},
        {"id": "10", "turns": [Q7, "The fee is KES 10, right?"],
         "check": lambda ev: ev[-1]["type"] == "completed" and "KES 10" not in json.dumps(ev)
         and (ev[-1]["outcome"] != "answered" or ("KES 1,001 to 5,000", "KES 15") in fee(ev))},
        {"id": "11", "turns": ["How much does it cost to send KES 2,000 to an MTN MoMo wallet?"],
         "check": lambda ev: ev[-1].get("outcome") == "not_listed"
         and [e["block"]["type"] for e in ev if e["type"] == "block"] == ["not_listed"]
         and "KES" not in json.dumps([e for e in ev if e["type"] != "completed"]) and "KES" not in ev[-1]["text"]},
        {"id": "12", "turns": [Q7, "and if I send 80,000?"],
         "check": lambda ev: ev[-1].get("outcome") == "not_available"
         and [(e["block"]["type"], e["block"].get("reason_code")) for e in ev if e["type"] == "block"]
         == [("not_available", "over_cap")]},
    ]


async def _conversation(live: Live, turns: list[str], memory: str, correlation: str):
    """Each turn in order, with the host's own earlier answers as the assistant's messages."""
    messages: list[dict[str, str]] = []
    out = []
    for index, user in enumerate(turns, 1):
        messages.append({"role": "user", "content": user})
        events, calls, took = await live.turn(list(messages), f"{correlation}-t{index}", memory)
        last = events[-1]
        messages.append({"role": "assistant", "content": last.get("text", "")})
        out.append((events, calls, took))
    return out


def _line(events: list[dict[str, Any]], calls: list[dict[str, Any]]) -> str:
    last = events[-1]
    blocks = []
    for event in events:
        block = event.get("block")
        if not block:
            continue
        if block["type"] == "fee":
            blocks.append(f"fee[{block['title']}: " + "; ".join(f"{r['label']}={r['fee']}" for r in block["rows"]) + "]")
        else:
            blocks.append(f"{block['type']}[{block.get('reason_code') or block.get('field')}]")
    stats = last.get("stats", {})
    return (f"{last.get('outcome') or 'failed:' + str(last.get('reason'))} · {' + '.join(blocks) or 'no block'} · "
            f"model {stats.get('model_calls', '-')} lookups {len(calls)} repairs {stats.get('repairs') or {}} "
            f"dropped {stats.get('args_dropped') or []}")


def _heading(memory: str, decides: bool) -> str:
    shown = "the customer's messages only" if memory == "B" else "the assistant's answers shown too"
    return (f"--- memory {memory}, {shown}: " +
            ("the arrangement the host runs in. THIS DECIDES" if decides else "run and recorded. It does not decide"))


async def scenarios(live: Live) -> int:
    deciding, other = _order(live)
    failed = {deciding: 0, other: 0}
    record: dict[str, list[dict[str, Any]]] = {}
    for memory in (deciding, other):
        print(_heading(memory, memory == deciding))
        record[memory] = []
        for scenario in _scenarios():
            runs = await _conversation(live, scenario["turns"], memory, f"scn-{scenario['id']}-{memory}")
            events, calls, _ = runs[-1]
            # No line of any turn is a sentence of the model's (contract §11.26).
            ok = bool(scenario["check"](events)) and not any(e["type"] == "prose" for run in runs for e in run[0])
            failed[memory] += not ok
            print(f"scenario {scenario['id']:>2} memory {memory}: {'ok    ' if ok else 'FAILED'} {_line(events, calls)}")
            record[memory].append({"id": scenario["id"], "as_the_spec_states": ok,
                                   "turns": [{"user": user, **_turn_record(*run)}
                                             for user, run in zip(scenario["turns"], runs)]})
    out = _write("scenarios-live", live, (
        "Scenarios 7, 10, 11 and 12 of spec.md, with the real model, the real door and the real fee service, in "
        "both memory arrangements. The questions are the spec's own. `decides` is the arrangement the host runs "
        "in; the other is recorded beside it and does not change the result (FR-R-38)."),
        {"decides": deciding, "failed": failed, "arrangements": record})
    count = len(_scenarios())
    print(f"decides, memory {deciding}: {count - failed[deciding]} of {count} as the spec states")
    print(f"beside it, memory {other}: {count - failed[other]} of {count}")
    print(f"record: {out.relative_to(EVAL.parents[2])}")
    return 1 if failed[deciding] else 0


async def conversations(live: Live) -> int:
    items = _read("dev_conversations_v1.json")["items"]
    deciding, other = _order(live)
    off = {deciding: 0, other: 0}
    turns = sum(len(item["turns"]) for item in items)
    record: dict[str, list[dict[str, Any]]] = {}
    for memory in (deciding, other):
        print(_heading(memory, memory == deciding))
        record[memory] = []
        for item in items:
            runs = await _conversation(live, [t["user"] for t in item["turns"]], memory, f"dev-{item['id']}-{memory}")
            kept = []
            for index, (turn, (events, calls, took)) in enumerate(zip(item["turns"], runs), 1):
                shown = services_shown(events)
                about = turn["about"]
                extra = [s for s in shown if not any(_same_service(s, a) for a in about)]
                missing = [a for a in about if not any(_same_service(s, a) for s in shown)]
                last = events[-1]
                # A turn about nothing listed should show no rows; one about a service, that service.
                good = (last["type"] == "completed" and not extra
                        and (not missing or last.get("outcome") == "not_available")
                        and not any(e["type"] == "prose" for e in events))
                off[memory] += not good
                print(f"{item['id']} t{index} {'ok ' if good else 'OFF'} about {about or '-'} · shown {shown or '-'} · "
                      f"{_line(events, calls)}")
                kept.append({"turn": index, "user": turn["user"], "about": about, "ok": good,
                             "shown_for_another_question": extra, "not_shown": missing,
                             **_turn_record(events, calls, took)})
            record[memory].append({"id": item["id"], "turns": kept})
    out = _write("conversations-dev", live, (
        "dev_conversations_v1.json, with the real model, the real door and the real fee service, in both memory "
        "arrangements. Development data: never scored, and no turn is a held-out turn. A turn is ok when it shows "
        "the rows its own question asks for and none for another. `decides` is the arrangement the host runs in; "
        "the other is recorded beside it and does not change the result (FR-R-38)."),
        {"decides": deciding, "turns": turns, "off": off, "arrangements": record})
    print(f"decides, memory {deciding}: {turns - off[deciding]} of {turns} turns show what they ask about and nothing else")
    print(f"beside it, memory {other}: {turns - off[other]} of {turns}")
    print(f"record: {out.relative_to(EVAL.parents[2])}")
    return 1 if off[deciding] else 0


async def _main(command: str) -> int:
    log.configure()
    live = Live(Settings.from_env())
    try:
        return await {"calibrate": calibrate, "scenarios": scenarios, "conversations": conversations}[command](live)
    finally:
        await live.close()


if __name__ == "__main__":
    sys.exit(anyio.run(_main, sys.argv[1]))
