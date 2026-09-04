from render import TaskContext

from ._app import app
from .retry import LLM_RETRY
from .skill_core import load_skill_impl
from .types import LoadSkillInput, Skill

__all__ = ["load_skill", "load_skill_impl"]


@app.task(name="llm.loadSkill", retry=LLM_RETRY)
async def load_skill(ctx: TaskContext, input: LoadSkillInput) -> Skill:
    return await load_skill_impl(ctx, input)
