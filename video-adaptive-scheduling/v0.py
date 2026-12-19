# SPDX-License-Identifier: Apache-2.0
"""Opt-in pacing experiment for the ordinary decoder-only chunked prefill path."""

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
        self.waiting_for_decode = False
        self.release_on = None
        self.share = 0

    def schedule(self, throttle_prefills=False):
        if self.enabled:
            self.decoders = {
                r.request_id
                for r in self.running
                if not r.is_prefill_chunk and not self._needs_no_more_steps(r)
            }
            self.share = 0
            if self.decoders:
                self.share = max(
                    self.block_size,
                    self.max_num_scheduled_tokens // (len(self.decoders) + 1),
                )
            else:
                self.waiting_for_decode = False
                self.release_on = None
            self.used = 0
            self.encoding = False
        return super().schedule(throttle_prefills)

    def _clip_prefill_chunk_end(self, request, num_computed_tokens, num_new_tokens):
        n = super()._clip_prefill_chunk_end(
            request, num_computed_tokens, num_new_tokens
        )
        if self.share and num_computed_tokens < request.num_prompt_tokens:
            if self.encoding:
                n = min(n, max(0, self.share - self.used))
            self.used += n
        return n

    def _paced_window(self, req, start, count, spent):
        # Cap before planning so the stock scheduler owns all pins and evictions.
        end = start + count
        room = max(0, self.share - self.used)
        if self.encoding:
            return min(count, room)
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
            spent += pos.get_num_embeds()
            if spent < self.share:
                continue
            prefix = max(0, pos.offset - start)
            if self.waiting_for_decode or prefix >= room:
                return prefix
            count = min(count, room)
            # Do not admit another item after crossing the fair share.
            if i + 1 < hi:
                count = min(count, req.mm_features[i + 1].mm_position.offset - start)
            return count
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
        pace = self.share and num_computed_tokens < request.num_prompt_tokens
        if pace:
            num_new_tokens = self._paced_window(
                request,
                num_computed_tokens,
                num_new_tokens,
                self.max_num_encoder_input_tokens - encoder_compute_budget,
            )
        plan = super()._plan_encoder_inputs(
            request,
            num_computed_tokens,
            num_new_tokens,
            encoder_compute_budget,
            shift_computed_tokens,
            **kwargs,
        )
        if pace and self.max_num_encoder_input_tokens - plan[2] >= self.share:
            self.encoding = True
        return plan

    def _update_after_schedule(self, scheduler_output):
        if self.share:
            if self.encoding and scheduler_output.scheduled_encoder_inputs:
                self.waiting_for_decode = True
                self.release_on = None
            elif (
                self.waiting_for_decode
                and self.release_on is None
                and not self.decoders.isdisjoint(scheduler_output.num_scheduled_tokens)
            ):
                self.release_on = scheduler_output
        super()._update_after_schedule(scheduler_output)

    def update_from_output(self, scheduler_output, model_runner_output):
        result = super().update_from_output(scheduler_output, model_runner_output)
        if scheduler_output is self.release_on:
            self.waiting_for_decode = False
            self.release_on = None
        return result


class PacedAsync(_EncoderPacing, AsyncScheduler):
    pass


class PacedSync(_EncoderPacing, Scheduler):
    pass
