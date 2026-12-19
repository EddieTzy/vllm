"""Opt-in scheduling diagnostic, instrument only the separate trace run."""

import json
import os
import time

from vllm.v1.core.sched.async_scheduler import AsyncScheduler

from pacing11 import PacedAsync


class Timeline:
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.ticks = open(
            "/study/adaptive/" + os.environ["TRACE_RUN"] + ".steps",
            "a",
            buffering=32768,
        )
        self.submitted = {}
        self.admission = {}

    def add_request(self, request):
        self.admission[request.request_id] = time.monotonic_ns()
        return super().add_request(request)

    def _update_after_schedule(self, scheduler_output):
        out = scheduler_output
        if out.total_num_scheduled_tokens:
            in_prefill = [
                (
                    r,
                    self.requests[r].num_computed_tokens,
                    n,
                    self.requests[r].num_prompt_tokens,
                )
                for r, n in out.num_scheduled_tokens.items()
                if self.requests[r].num_computed_tokens
                < self.requests[r].num_prompt_tokens
            ]
            work = [
                (r, i, self.requests[r].get_num_encoder_embeds(i))
                for r, inds in out.scheduled_encoder_inputs.items()
                for i in inds
            ]
            self.submitted[id(out)] = (
                self.current_step,
                time.monotonic_ns(),
                out.total_num_scheduled_tokens,
                len(out.num_scheduled_tokens) - len(in_prefill),
                in_prefill,
                work,
                list(out.num_scheduled_tokens),
                {
                    r: self.admission.pop(r)
                    for r in out.num_scheduled_tokens
                    if r in self.admission
                },
            )
        return super()._update_after_schedule(out)

    def update_from_output(self, scheduler_output, model_runner_output):
        row = self.submitted.pop(id(scheduler_output), None)
        if row:
            now = time.monotonic_ns()
            self.ticks.write(json.dumps([*row, now]) + "\n")
            self.ticks.flush()
        return super().update_from_output(scheduler_output, model_runner_output)


class Observe(Timeline, PacedAsync):
    pass


class ObserveBase(Timeline, AsyncScheduler):
    pass
