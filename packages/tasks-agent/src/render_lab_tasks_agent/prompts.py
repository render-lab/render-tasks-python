"""Pure prompt builders for observable agent decisions."""

import json

from render_lab_tasks_core.http import js_string, nullish

from . import types as t


def compact(value: t.Json) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def format_history(history: list[t.AgentStepRecord]) -> str:
    if not history:
        return "(none yet)"
    lines = []
    for i, item in enumerate(history):
        parts = [f"{i + 1}."]
        if item.get("thought"):
            parts.append("thought: " + item["thought"])
        if item.get("tool"):
            parts.append(f"tool: {item['tool']}({compact(item.get('args', {}))})")
        if "observation" in item:
            parts.append("observation: " + item["observation"])
        lines.append(" ".join(parts))
    return "\n".join(lines)


def build_step_prompt(input: t.StepInput) -> tuple[str, str]:
    tools = (
        "\n".join(
            f"- {tool['name']}: {tool['description']} (args JSON Schema: "
            f"{compact(tool['parameters'])})"
            for tool in input["tools"]
        )
        or "(no tools available)"
    )
    lines = [input["system"].strip()] if "system" in input else []
    system = "\n".join(
        lines
        + [
            "You are a ReAct agent. You accomplish a goal by choosing one action at a time,",
            "observing the result, and repeating until you can answer.",
            "",
            "Available tools:",
            tools,
            "",
            "Respond with ONLY a single JSON object. No prose, no explanation, no markdown fences.",
            'To call a tool: {"type":"tool","tool":"<name>","args":{ ... },"thought":"<why>"}',
            'To finish: {"type":"final","answer":"<the answer>","thought":"<why>"}',
            'The tool name MUST be one of the names listed above. Use type "final" '
            "once you have enough information.",
        ]
    )
    prompt = "\n".join(
        [
            f"Goal: {input['goal']}",
            "",
            "Steps so far:",
            format_history(input["history"]),
            "",
            "What is your next action? Respond with ONLY the JSON object.",
        ]
    )
    return system, prompt


def build_plan_prompt(input: t.PlanInput) -> tuple[str, str]:
    system = "\n".join(
        [
            "You are a planning assistant. Break a goal into a short, ordered list of",
            "concrete steps an agent could execute.",
            "",
            'Respond with ONLY a JSON object of the form {"steps":["first step","second step"]}.',
            "No prose, no markdown fences. Keep it to at most 6 steps.",
        ]
    )
    return system, f"Goal: {input['goal']}" + (
        f"\nContext:\n{input['context']}" if input.get("context") else ""
    ) + "\nProduce the plan as JSON now."


def build_reflect_prompt(input: t.ReflectInput) -> tuple[str, str]:
    system = "\n".join(
        [
            "You are a critical reviewer of an agent's progress. Decide whether the goal",
            "has been achieved and give a one-line critique of what to do next.",
            "",
            'Respond with ONLY a JSON object of the form {"done":true|false,"critique":"..."}.',
            "No prose, no markdown fences.",
        ]
    )
    return system, "\n".join(
        [
            f"Goal: {input['goal']}",
            "",
            "Steps so far:",
            format_history(input["history"]),
            "",
            "Is the goal achieved? Respond with ONLY the JSON object.",
        ]
    )


def build_compress_prompt(input: t.CompressHistoryInput) -> tuple[str, str]:
    maximum = js_string(nullish(input.get("maxWords"), 150))
    system = "\n".join(
        [
            "You compress an AI agent's scratchpad into a short summary so it fits in a",
            "limited context window. Preserve the key facts, decisions, and open threads;",
            "drop redundancy and verbatim tool output.",
            "",
            f"Respond with ONLY the summary as plain prose, at most {maximum} words.",
            "No preamble, no markdown fences, no bullet headers.",
        ]
    )
    return system, "\n".join(
        ["History to summarize:", format_history(input["history"]), "", "Write the summary now."]
    )


def build_route_prompt(input: t.RouteInput) -> tuple[str, str]:
    routes = "\n".join(f"- {r['name']}: {r['description']}" for r in input["routes"])
    system = "\n".join(
        [
            "You are a router. Given a goal and a set of named routes, pick the single",
            "best route to handle the goal.",
            "",
            "Available routes:",
            routes,
            "",
            'Respond with ONLY a JSON object of the form {"route":"<name>","reasoning":"..."}.',
            "The route MUST be exactly one of the names listed above. No prose, "
            "no markdown fences.",
        ]
    )
    return system, "\n".join(
        [f"Goal: {input['goal']}", "", "Which route? Respond with ONLY the JSON object."]
    )
