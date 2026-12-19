# SPDX-License-Identifier: Apache-2.0
"""Opt-in pacing experiment for the ordinary decoder-only chunked prefill path."""

from math import isqrt

from vllm.multimodal.utils import get_mm_features_in_window
from vllm.v1.core.sched.async_scheduler import AsyncScheduler
from vllm.v1.core.sched.scheduler import Scheduler


class _EncoderPacing:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cfg = self.scheduler_config
        self.enabled = (
            self.max_num_encoder_input_tokens > 0
            and cfg.enable_chunked_prefill
            and not cfg.disable_chunked_mm_input
            and not cfg.long_prefill_token_threshold
            and not self.is_encoder_decoder
            and not self.is_mm_encoder_only
            and not self.need_mamba_block_aligned_split
            and self.prefill_chunk_alignment == 1
            and not self.vllm_config.speculative_config
            and self.num_sampled_tokens_per_step == 1
            and self.connector is None
            and self.ec_connector is None
            and self.prefill_hold is None
            and self.parallel_config.pipeline_parallel_size == 1
            and self.parallel_config.data_parallel_size == 1
        )
        self.decoders = set()
        self.stop_admitting = False

    def schedule(self, throttle_prefills=False):
        if self.enabled:
            self.decoders = {
                r.request_id
                for r in self.running
                if not r.is_prefill_chunk and not self._needs_no_more_steps(r)
            }
            self.stop_admitting = False
            self.used = 0
            self.available = self.max_num_scheduled_tokens - len(self.decoders)
            # Use the encoder capacity as a common work unit even if a small
            # decoder token limit would fit only part of a single video.
            self.span = self.max_num_encoder_input_tokens
            self.remaining = self.span * self.span
            self.spent = 0
            queued = len(self.waiting)
            self.slack = self.available * queued // max(1, queued + len(self.decoders))
        return super().schedule(throttle_prefills)

    def _next_waiting_queue(self, take_async_kv):
        # A pacing refusal means the mixed batch is full for this turn.
        # Do not scan for a cheaper prompt behind the head of the queue.
        if self.stop_admitting:
            return None
        return super()._next_waiting_queue(take_async_kv)

    def _fit(self, start, spent):
        # Model dense token work separately from causal pairs. Solve for the
        # largest n with n (2E + 2p + n + 1) + E * encoder_rows <= remaining.
        width = 2 * (start + self.span) + 1
        # Spend extra capacity on continuations when queues build up.
        # Large vision encodes get no extra allowance.
        bonus = self.slack * max(0, self.span - 2 * spent)
        left = max(0, self.remaining + bonus - spent * self.span)
        fit = (isqrt(width * width + 4 * left) - width) // 2
        return max(fit, self.block_size - self.used)

    def _clip_prefill_chunk_end(self, request, num_computed_tokens, num_new_tokens):
        n = super()._clip_prefill_chunk_end(
            request, num_computed_tokens, num_new_tokens
        )
        if self.decoders and num_computed_tokens < request.num_prompt_tokens:
            if not request.has_encoder_inputs and self.spent:
                n = min(n, self._fit(num_computed_tokens, self.spent))
            if self.used and not n and num_new_tokens:
                self.stop_admitting = True
            self.used += n
            self.remaining -= n * (2 * (self.span + num_computed_tokens) + n + 1)
        return n

    def _paced_window(self, req, start, count, spent):
        count = min(count, max(0, self.available - self.used), self._fit(start, spent))
        if not count:
            return 0
        end = start + count
        lo, hi = get_mm_features_in_window(req.mm_features, start, end)
        seen = set()
        for i in range(lo, hi):
            feature = req.mm_features[i]
            pos = feature.mm_position
            if feature.identifier in seen:
                continue
            if (
                self.encoder_cache_manager.get_cached_num_encoder_embeds(req, i)
                is not None
            ):
                continue
            left, right = pos.get_embeds_indices_in_range(
                max(0, start - pos.offset), min(pos.length, end - pos.offset)
            )
            if left == right:
                continue
            seen.add(feature.identifier)
            if spent + pos.get_num_embeds() > self.span:
                # The original planner cannot admit this item in the current
                # batch. Preserve its ability to reuse cached items behind it.
                return count
            spent += pos.get_num_embeds()
            prefix = max(0, pos.offset - start)
            # An indivisible encoder may use the whole mixed-step allowance.
            # Leave a KV block of prefill for forward progress in that case.
            room = self._fit(start, spent)
            if prefix >= room:
                return prefix
            count = min(count, room)
            end = start + count
            if i + 1 < hi and req.mm_features[i + 1].mm_position.offset >= end:
                break
        return count

    def _plan_encoder_inputs(
        self,
        request,
        num_computed_tokens,
        num_new_tokens,
        encoder_compute_budget,
        shift_computed_tokens,
        **kwargs,
    ):
        pace = self.decoders and num_computed_tokens < request.num_prompt_tokens
        if pace:
            wanted = num_new_tokens
            num_new_tokens = self._paced_window(
                request,
                num_computed_tokens,
                num_new_tokens,
                self.max_num_encoder_input_tokens - encoder_compute_budget,
            )
            if self.used and wanted and not num_new_tokens:
                self.stop_admitting = True
        plan = super()._plan_encoder_inputs(
            request,
            num_computed_tokens,
            num_new_tokens,
            encoder_compute_budget,
            shift_computed_tokens,
            **kwargs,
        )
        if pace and plan[0]:
            self.spent = self.max_num_encoder_input_tokens - plan[2]
        return plan


class PacedAsync(_EncoderPacing, AsyncScheduler):
    pass


class PacedSync(_EncoderPacing, Scheduler):
    pass
