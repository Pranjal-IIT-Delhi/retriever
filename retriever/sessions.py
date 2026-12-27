"""How the console runs its questions: all in one session, or each in its own (`question_session`).

A session is one asyncio loop with the model connection opened in it. A connection cannot be used from
another loop, so what is kept between questions must be kept in one session:

- same (the default): one loop for all of them; the connection is used again while it is still open (the
  client closes one after 5 idle seconds)
- new: each question gets a loop and a connection of its own, closed when it ends

The conversation (what earlier questions found) is kept either way; `follow_ups` decides that.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any


class QuestionSession:
    """Keeps the pipeline, and the model it found, until a setting changes."""

    def __init__(self, make_pipeline: Callable[[Any], Any]) -> None:
        self.make_pipeline = make_pipeline
        self.key: str | None = None
        self.pipeline: Any = None
        self.runner: asyncio.Runner | None = None

    def run(self, settings, ask: Callable[[Any], Awaitable[Any]]) -> Any:
        """What `ask(pipeline)` returns, run to its end; its exceptions and Ctrl+C come through."""
        key = settings.model_dump_json()
        if self.key != key:
            self.close()
            self.key, self.pipeline = key, self.make_pipeline(settings)
        if settings.question_session == "new":
            return asyncio.run(self._alone(ask))
        if self.runner is None:
            self.runner = asyncio.Runner()
        return self.runner.run(self._shared(ask))

    async def _alone(self, ask) -> Any:
        try:
            return await ask(self.pipeline)
        finally:
            await self.pipeline.close()

    async def _shared(self, ask) -> Any:
        try:
            return await ask(self.pipeline)
        finally:  # a question that ended early leaves nothing running into the next one
            left = asyncio.all_tasks() - {asyncio.current_task()}
            for task in left:
                task.cancel()
            await asyncio.gather(*left, return_exceptions=True)

    def close(self) -> None:
        if self.runner is not None:
            runner, self.runner = self.runner, None
            try:
                runner.run(self.pipeline.close())
            finally:
                runner.close()
