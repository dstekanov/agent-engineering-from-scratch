"""Generate version 1 synthetic OTLP exports. No EGO or network dependency."""
import hashlib
import json
import sys
from pathlib import Path


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def ident(label, length=16):
    return hashlib.sha256(label.encode()).hexdigest()[:length]


def attrs(items):
    return [{"key": k, "value": {"intValue" if isinstance(v, int) else "stringValue": str(v)}}
            for k, v in sorted(items.items())]


def turn(case, i=1):
    prefix = f"005-{case}-{i}"
    trace = ident(prefix, 32)
    root = ident(prefix + "-agent")
    base = 1798358400000 + i * 10000

    def span(key, name, ms, end, tags):
        result = {"traceId": trace, "spanId": ident(prefix + "-" + key), "name": name,
                  "startTimeUnixNano": str((base + ms) * 1000000),
                  "endTimeUnixNano": str((base + end) * 1000000), "attributes": attrs(tags)}
        if key != "agent":
            result["parentSpanId"] = root
        return result

    def tool(key, name, start, outcome):
        return span(key, "execute_tool " + name, start, start + 100, {
            "gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name,
            "gen_ai.tool.call.id": key + str(i), "gen_ai.tool.call.arguments": args,
            "gen_ai.tool.call.result": compact({"outcome": outcome, "item": i})})

    args = compact({"item": i, "value": "amber"})
    request = f"Save amber for item {i} and confirm the stored value."
    answer = f"Item {i} is stored as amber."
    agent = span("agent", "invoke_agent ledger", 0, 5000, {"gen_ai.operation.name": "invoke_agent"})
    model = {"gen_ai.request.model": "synthetic-model", "gen_ai.agent.name": "ledger",
             "gen_ai.usage.input_tokens": 30, "gen_ai.usage.output_tokens": 18}
    if case == "D":
        def call(key, ms, user, response):
            return span(key, "chat", ms, ms + 500, {
                **model, "openinference.span.kind": "LLM", "input.value": user, "output.value": response})
        return [agent, call("draft", 100, request, "I will request the write."),
                call("review", 1100, "Check the read-back before confirming.", "DENIED. No update.")]
    msg = {"role": "assistant", "content": answer, "tool_calls": [
        {"id": "write" + str(i), "type": "function", "function": {"name": "save", "arguments": args}}]}
    llm = span("model", "chat", 100, 900, {
        **model, "gen_ai.operation.name": "chat",
        "gen_ai.input.messages": compact([{"role": "user", "content": request}]),
        "gen_ai.output.messages": compact([msg])})
    success = case in {"A", "E", "G", "C-ok", "C-no"}
    write = tool("write", "save", 1000, "ACCEPTED" if success else "DENIED - item unchanged")
    ok = case == "C-ok"
    return [agent, llm, write,
            tool("check", "verify", 2000, "MATCH amber" if ok else "DENIED - mismatch"),
            tool("read", "read_back", 3000, "DURABLE amber" if ok else "DENIED - absent"),
            span("extra", "verification", 4000, 4100, {"synthetic.verdict": "DENIED - absent"})]


def export(case, spans):
    return {"resourceSpans": [{"resource": {"attributes": attrs({
        "ego.session_name": "study005-" + case, "service.name": "fictional-ledger", "service.version": "v1"})},
        "scopeSpans": [{"scope": {"name": "synthetic.ledger"}, "spans": spans}]}]}


def generate():
    batches = {}

    def add(name, case, *steps):
        batches[name] = [export(case, step) for step in steps]

    a = turn("A")
    add("A", "A", a[:3], a[:1])
    for case in ("B", "G-change", "H"):
        parts = turn(case)
        add(case, case, parts[:2], parts[2:3])
    for case in ("C-ok", "C-no"):
        c = turn(case)
        add(case, case, c[:3], c[3:4], c[4:5])
    d = turn("D")
    add("D", "D", d[1:], d[:1])
    add("E", "E", turn("E")[:3], turn("E", 2)[:3])
    turns = [turn("F", i) for i in range(1, 6)]
    five = [s for t in turns for s in t[:2]]
    for label, index in (("in", 4), ("out", 0)):
        add("F-" + label, "F", five, turns[index][2:3])
    g = turn("G")
    add("G-dup", "G", g[:3], g[:3])
    add("G-order", "G", list(reversed(g[:3])))
    add("G-extra", "G", g[:3], g[-1:])
    return batches


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as out:
        for arm, exports in generate().items():
            for step, body in enumerate(exports):
                raw = compact(body)
                out.write(compact({"arm": arm, "step": step, "body": body,
                                   "sha256": hashlib.sha256(raw.encode()).hexdigest()}) + "\n")
