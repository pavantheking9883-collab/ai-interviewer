"""
Performance Budget Configuration Tests

Validates that the configured performance budgets in config.py are:
1. Internally consistent
2. Arithmetically achievable
3. All budget fields present and within expected ranges

These tests run in CI on every commit — zero infrastructure required.
"""
from __future__ import annotations

import pytest

from app.config import get_settings


@pytest.mark.performance
class TestPerformanceBudgetConfiguration:
    """Validate performance budget configuration consistency."""

    @pytest.fixture(autouse=True)
    def settings(self):
        self.s = get_settings()

    def test_e2e_target_achievable_from_components(self):
        """
        E2E target must be achievable from component budgets.
        Sum of critical path components must be < E2E target.
        """
        # Critical path: STT final + Context Enrichment + Prompt + LLM first token
        #                + TTS first chunk + WS serialization
        critical_path_ms = (
            self.s.PERF_STT_FINAL_RESULT_MS        # 1000
            + self.s.PERF_CONTEXT_ENRICHMENT_MS     # 100
            + self.s.PERF_LLM_PROMPT_BUILD_MS       # 100
            + self.s.PERF_LLM_FIRST_TOKEN_MS        # 700
            + self.s.PERF_TTS_FIRST_CHUNK_MS        # 300
            + self.s.PERF_WS_SERIALIZE_MS           # 20
        )
        assert critical_path_ms <= self.s.PERF_E2E_TARGET_MS, (
            f"Critical path sum {critical_path_ms}ms exceeds E2E target "
            f"{self.s.PERF_E2E_TARGET_MS}ms — budget is impossible"
        )

    def test_e2e_target_below_maximum(self):
        """E2E target must be strictly less than E2E maximum."""
        assert self.s.PERF_E2E_TARGET_MS < self.s.PERF_E2E_MAX_MS, (
            f"E2E target ({self.s.PERF_E2E_TARGET_MS}ms) must be "
            f"< maximum ({self.s.PERF_E2E_MAX_MS}ms)"
        )

    def test_stt_partial_before_final(self):
        """STT first partial must arrive before final transcript."""
        assert self.s.PERF_STT_FIRST_PARTIAL_MS < self.s.PERF_STT_FINAL_RESULT_MS

    def test_llm_first_token_before_complete_response(self):
        """LLM first token must arrive before full response completes."""
        assert self.s.PERF_LLM_FIRST_TOKEN_MS < self.s.PERF_LLM_RESPONSE_AVG_MS

    def test_tts_first_chunk_before_complete(self):
        """TTS first chunk must arrive before full synthesis completes."""
        assert self.s.PERF_TTS_FIRST_CHUNK_MS < self.s.PERF_TTS_COMPLETE_MS

    def test_db_simple_faster_than_complex(self):
        """Simple DB queries must be faster than complex queries."""
        assert self.s.PERF_DB_SIMPLE_QUERY_MS < self.s.PERF_DB_COMPLEX_QUERY_MS

    def test_memory_retrieval_within_context_enrichment(self):
        """Memory retrieval must fit within context enrichment budget."""
        assert self.s.PERF_MEMORY_RETRIEVAL_MS < self.s.PERF_CONTEXT_ENRICHMENT_MS

    def test_vad_latency_within_reasonable_range(self):
        """VAD latency must be low enough to be transparent in the pipeline."""
        assert 0 < self.s.PERF_VAD_MAX_LATENCY_MS <= 50

    def test_ws_connection_within_budget(self):
        """WebSocket connection must be fast enough for responsive UX."""
        assert 0 < self.s.PERF_WS_CONNECT_MS <= 500

    def test_all_budget_fields_positive(self):
        """All performance budget values must be positive integers."""
        budget_fields = [
            "PERF_VAD_MAX_LATENCY_MS",
            "PERF_STT_FIRST_PARTIAL_MS",
            "PERF_STT_FINAL_RESULT_MS",
            "PERF_LLM_PROMPT_BUILD_MS",
            "PERF_LLM_FIRST_TOKEN_MS",
            "PERF_LLM_RESPONSE_AVG_MS",
            "PERF_TTS_FIRST_CHUNK_MS",
            "PERF_TTS_COMPLETE_MS",
            "PERF_E2E_TARGET_MS",
            "PERF_E2E_MAX_MS",
            "PERF_WS_CONNECT_MS",
            "PERF_WS_SERIALIZE_MS",
            "PERF_DB_SIMPLE_QUERY_MS",
            "PERF_DB_COMPLEX_QUERY_MS",
            "PERF_MEMORY_RETRIEVAL_MS",
            "PERF_CONTEXT_ENRICHMENT_MS",
        ]
        for field in budget_fields:
            value = getattr(self.s, field)
            assert value > 0, f"{field} must be positive, got {value}"

    def test_budget_summary(self):
        """Print budget summary for visibility in CI output."""
        s = self.s
        total_pipeline = (
            s.PERF_STT_FINAL_RESULT_MS
            + s.PERF_CONTEXT_ENRICHMENT_MS
            + s.PERF_LLM_PROMPT_BUILD_MS
            + s.PERF_LLM_FIRST_TOKEN_MS
            + s.PERF_TTS_FIRST_CHUNK_MS
            + s.PERF_WS_SERIALIZE_MS
        )
        slack = s.PERF_E2E_TARGET_MS - total_pipeline
        print(f"\n  Pipeline total: {total_pipeline}ms / target: {s.PERF_E2E_TARGET_MS}ms "
              f"(slack: {slack}ms)")
        # Always pass — informational only
        assert True
