"""Registration-free skill text loading, caching, and prompt composition."""

import asyncio
import os
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
from render import TaskContext

from .types import LoadSkillInput, Skill


async def fetch_text(url: str) -> str:
    async with httpx.AsyncClient(
        timeout=30, follow_redirects=True, transport=httpx.AsyncHTTPTransport(retries=0)
    ) as client:
        response = await client.get(url)
        if not response.is_success:
            raise ValueError(f"skill fetch failed ({response.status_code}): {url}")
        return response.text


async def read_text_file(path: str) -> str:
    return await asyncio.to_thread(Path(path).read_text, encoding="utf-8")


@dataclass(frozen=True)
class SkillDeps:
    fetch_text: Callable[[str], Awaitable[str]] = fetch_text
    read_text_file: Callable[[str], Awaitable[str]] = read_text_file


_cache: dict[tuple[str, int], Skill] = {}


def clear_skill_cache() -> None:
    _cache.clear()


async def read_source(source: str, deps: SkillDeps) -> str:
    if source.startswith("github:"):
        match = re.fullmatch(r"([^/@#]+)/([^/@#]+)@([^#]+)(?:#(.+))?", source[7:])
        if not match:
            raise ValueError(
                f'bad github skill source "{source}" — expected '
                f"github:owner/repo@<pinned-sha>[#path/to/SKILL.md]"
            )
        owner, repo, ref, path = match.groups()
        return await deps.fetch_text(
            f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path or 'SKILL.md'}"
        )
    if re.match(r"^https?://", source, re.I):
        return await deps.fetch_text(source)
    if source.startswith("file:"):
        return await deps.read_text_file(source[5:])
    if ":" in source:
        raise ValueError(
            f'unsupported skill source "{source}" — use github:, https:, file:, or '
            f"an installed skill name"
        )
    if not source or re.search(r"[/\\]|\.\.", source):
        raise ValueError(
            f'bad skill name "{source}" — expected a bare installed-skill name (e.g. "no-ai-slop")'
        )
    dirs = (
        [d for d in os.environ["SKILLS_PATH"].split(os.pathsep) if d]
        if os.environ.get("SKILLS_PATH")
        else [".agents/skills", ".claude/skills", "skills"]
    )
    tried = []
    for directory in dirs:
        path = str(Path(directory) / source / "SKILL.md")
        tried.append(path)
        try:
            return await deps.read_text_file(path)
        except Exception:
            pass
    raise ValueError(
        f'skill "{source}" not found (tried: {", ".join(tried)}) — install it with '
        f"`npx skills add <owner>/<repo>` or set SKILLS_PATH"
    )


async def load_skill_impl(
    ctx: TaskContext, input: LoadSkillInput, *, deps: SkillDeps | None = None
) -> Skill:
    source = input["source"].strip()
    maximum = int(input.get("maxChars", 32000))
    key = (source, maximum)
    if key in _cache:
        return _cache[key].copy()
    raw = await read_source(source, deps or SkillDeps())
    text = raw.strip()[:maximum]
    if not text:
        raise ValueError(f"skill source is empty: {source}")
    fm = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", text)

    def field(name: str) -> str:
        found = re.search(rf"^{name}:\s*(.+)$", fm[1], re.M) if fm else None
        return found[1].strip() if found else ""

    result: Skill = {
        "name": field("name"),
        "description": field("description"),
        "text": text,
        "source": source,
    }
    _cache[key] = result
    return result.copy()


async def compose_system_with_skills(
    ctx: TaskContext, skills: list[str] | None, system: str | None, deps: SkillDeps | None = None
) -> str | None:
    if not skills:
        return system
    loaded = await asyncio.gather(
        *(load_skill_impl(ctx, {"source": source}, deps=deps) for source in skills)
    )
    section = "\n\n".join(f"# Skill: {s['name'] or s['source']}\n\n{s['text']}" for s in loaded)
    return "\n\n".join(part for part in (section, system) if part)
