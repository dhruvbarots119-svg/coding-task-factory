"""A small coding agent for Harbor: one shell command per turn, inside the task's container.

    harbor run -p TASK -a taskfactory.agent:ShellAgent -m claude-haiku-5-5 -k 1 -o OUT -y

The model is called from the host, so no key ever enters the container.
"""

from __future__ import annotations

import asyncio
import os
import re
from typing import override

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from . import llm
from .config import REPO

MAX_TURNS = 25
MAX_OUTPUT = 6000

SYSTEM = """You are a software engineer working in a Linux container. The repository is in /app.
Implement the requirement you are given, then check your work by running code and existing tests.
Each reply contains one short thought and exactly one shell command:
<run>
command, may span several lines
</run>
You then see its output. Edit files with python or a heredoc. Read only the parts of large files you
need. When the work is complete, reply with <done/> instead of a command. Every command runs in the
container in /app; ignore any other working directory you are told about."""


class ShellAgent(BaseAgent):
    skip_model_parsing = True

    @staticmethod
    @override
    def name() -> str:
        return "taskfactory-shell"

    @override
    def version(self) -> str:
        return "1.0.0"

    @override
    async def setup(self, environment: BaseEnvironment) -> None:
        pass

    @override
    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        if self.model_name:
            os.environ["TF_MODEL"] = self.model_name
        history, used = f"<requirement>\n{instruction}\n</requirement>", [0, 0]
        for turn in range(1, MAX_TURNS + 1):
            reply, usage = await asyncio.to_thread(llm.call, SYSTEM, f"{history}\n\nTurn {turn} of {MAX_TURNS}:")
            used = [used[0] + usage["input_tokens"], used[1] + usage["output_tokens"]]
            context.n_input_tokens, context.n_output_tokens = used
            command = re.search(r"<run>\n?(.*?)\n?</run>", reply, re.S)
            if not command and "<done/>" in reply:
                break
            if command:
                result = await environment.exec(command.group(1), cwd="/app", timeout_sec=180)
                output = (result.stdout or "") + (result.stderr or "")
                if len(output) > MAX_OUTPUT:
                    output = f"{output[:MAX_OUTPUT // 2]}\n[...]\n{output[-MAX_OUTPUT // 2:]}"
                output = f"[exit {result.return_code}]\n{output}"
            else:
                output = "Reply with exactly one <run> command, or <done/>."
            history += f"\n\n<reply>\n{reply}\n</reply>\n<output>\n{output}\n</output>"
            (self.logs_dir / "transcript.txt").write_text(history)
        diff = await environment.exec(f"git add -AN . && git diff HEAD --no-color --no-ext-diff -- {' '.join(REPO.edit_roots)}", cwd="/app")
        (self.logs_dir / "final.patch").write_text(diff.stdout or "")
