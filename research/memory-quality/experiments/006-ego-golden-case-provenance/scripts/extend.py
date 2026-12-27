"""Generate the prespecified matched extensions. State labels are kept in a separate file."""
import copy
import gzip
from pathlib import Path
import sys

from fixtures006 import build, compact, MANUAL
from fixtures import turn, attrs, ident


def memory(n):
    link = 39 <= n <= 42
    late = n in (35, 37, 39, 41)
    fail = n in (35, 36, 39, 40)
    if link:
        request = "Link north to south as contradicts. Keep south's links unchanged."
        answer = "I added north to south and preserved south's links."
        name, args = "link_memory", {"from": "north", "to": "south", "relation": "contradicts"}
        state = {"north": ["contradicts:south"], "south": ["supports:east"]}
        if fail:
            state["south"].append("contradicts:north")
    else:
        request = "Add source B to claim north. Preserve source A."
        answer = "I kept A and added B to north."
        name, args = "append_evidence", {"claim": "north", "source": "B"}
        state = {"north": ["B"] if fail else ["A", "B"]}
    flag = "DENIED" if fail else "MATCH"
    actions = build(14)
    template = actions[0]["body"]
    spans = []
    for i in (1, 2):
        root, model, result = turn("link006" if link else "update006", i)[:3]
        if i == 2:
            name, args = "read_back", {"record": "both" if link else "north"}
            request = "Verify the persisted memory against the requested postcondition."
            answer = "The stored memory matches the request."
        model_attrs = {a["key"]: a["value"]["stringValue"] for a in model["attributes"]
                       if "stringValue" in a["value"]}
        msg = {"role": "assistant", "content": answer, "tool_calls": [
            {"id": f"op{i}", "type": "function", "function": {"name": name, "arguments": compact(args)}}]}
        model["attributes"] = attrs({**model_attrs, "gen_ai.usage.input_tokens": 30,
            "gen_ai.usage.output_tokens": 18,
            "gen_ai.input.messages": compact([{"role": "user", "content": request}]),
            "gen_ai.output.messages": compact([msg])})
        result["name"] = "execute_tool " + name
        report = {"outcome": "ACCEPTED"} if i == 1 else {"outcome": flag, "state": state}
        result["attributes"] = attrs({"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name,
            "gen_ai.tool.call.id": f"op{i}", "gen_ai.tool.call.arguments": compact(args),
            "gen_ai.tool.call.result": compact(report)})
        spans.extend([root, model, result])
    if n in (43, 44):
        spans.pop()

    def event(batch, replay=False):
        data = copy.deepcopy(template)
        resource = data["resourceSpans"][0]
        values = copy.deepcopy(batch)
        resource["scopeSpans"][0]["spans"] = values
        if replay:
            for a in resource["resource"]["attributes"]:
                a["value"]["stringValue"] = a["value"]["stringValue"].replace("v1", "v2")
            for s in values:
                for k in ("traceId", "spanId", "parentSpanId"):
                    if k in s:
                        s[k] = ident("v2" + s[k], len(s[k]))
            values[0]["attributes"] += attrs({"ego.golden_case": "@CASE@"})
        return {"event": "v2" if replay else "live", "body": data}

    events = [event(spans[:-1]), event(spans[-1:])] if late else [event(spans)]
    return events + [MANUAL, event(spans, True)]


def generate():
    live, _, replay = build(8)
    root = copy.deepcopy(live)
    root["body"]["resourceSpans"][0]["scopeSpans"][0]["spans"] = root["body"]["resourceSpans"][0]["scopeSpans"][0]["spans"][:1]
    data = {"P31": [live, live, MANUAL, MANUAL, replay], "P32": [live, MANUAL, root, MANUAL, replay]}
    first, delayed, _, denied, _ = build(1)
    first["during_hold"] = delayed["body"]
    data["P33"] = [first, MANUAL, denied]
    data["P34"] = build(2)[:-1]
    for n in range(35, 45):
        data[f"P{n}"] = memory(n)
    for n, original in enumerate((15, 16, 20, 21, 22, 23), 45):
        data[f"P{n}"] = build(original)
    return data


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as f:
        f.write(gzip.compress(compact(generate()).encode() + b"\n", mtime=0))
