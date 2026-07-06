#!/usr/bin/env python3
"""
Performance Budget Checker

Validates that configured performance budgets are internally consistent
and generates a budget compliance report.

Usage:
    python scripts/check_performance_budget.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Add backend root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def check_budget_consistency() -> Tuple[bool, List[str]]:
    """Validate that configured budgets are internally consistent."""
    violations = []

    try:
        # Import settings - validates Pydantic config loads correctly
        from app.config import get_settings
        settings = get_settings()

        budgets = {
            "VAD_MAX_LATENCY_MS": settings.PERF_VAD_MAX_LATENCY_MS,
            "STT_FIRST_PARTIAL_MS": settings.PERF_STT_FIRST_PARTIAL_MS,
            "STT_FINAL_RESULT_MS": settings.PERF_STT_FINAL_RESULT_MS,
            "LLM_PROMPT_BUILD_MS": settings.PERF_LLM_PROMPT_BUILD_MS,
            "LLM_FIRST_TOKEN_MS": settings.PERF_LLM_FIRST_TOKEN_MS,
            "LLM_RESPONSE_AVG_MS": settings.PERF_LLM_RESPONSE_AVG_MS,
            "TTS_FIRST_CHUNK_MS": settings.PERF_TTS_FIRST_CHUNK_MS,
            "TTS_COMPLETE_MS": settings.PERF_TTS_COMPLETE_MS,
            "E2E_TARGET_MS": settings.PERF_E2E_TARGET_MS,
            "E2E_MAX_MS": settings.PERF_E2E_MAX_MS,
            "WS_CONNECT_MS": settings.PERF_WS_CONNECT_MS,
            "WS_SERIALIZE_MS": settings.PERF_WS_SERIALIZE_MS,
            "DB_SIMPLE_QUERY_MS": settings.PERF_DB_SIMPLE_QUERY_MS,
            "DB_COMPLEX_QUERY_MS": settings.PERF_DB_COMPLEX_QUERY_MS,
            "MEMORY_RETRIEVAL_MS": settings.PERF_MEMORY_RETRIEVAL_MS,
            "CONTEXT_ENRICHMENT_MS": settings.PERF_CONTEXT_ENRICHMENT_MS,
        }

        print("  Configured performance budgets:")
        for name, value in budgets.items():
            print(f"    {name:<35} = {value}ms")

        print()

        # Rule 1: E2E target must be achievable from component budgets
        # Pipeline: STT + Context Enrichment + Prompt + LLM + TTS + WS
        min_pipeline = (
            settings.PERF_STT_FINAL_RESULT_MS
            + settings.PERF_CONTEXT_ENRICHMENT_MS
            + settings.PERF_LLM_PROMPT_BUILD_MS
            + settings.PERF_LLM_FIRST_TOKEN_MS
            + settings.PERF_TTS_FIRST_CHUNK_MS
            + settings.PERF_WS_SERIALIZE_MS
        )

        if min_pipeline > settings.PERF_E2E_TARGET_MS:
            violations.append(
                f"❌ Component sum ({min_pipeline}ms) exceeds E2E target "
                f"({settings.PERF_E2E_TARGET_MS}ms). "
                f"Budget is impossible to achieve."
            )
        else:
            slack = settings.PERF_E2E_TARGET_MS - min_pipeline
            print(f"  ✅ E2E budget feasible: components sum to {min_pipeline}ms "
                  f"(slack: {slack}ms)")

        # Rule 2: E2E target must be less than E2E maximum
        if settings.PERF_E2E_TARGET_MS >= settings.PERF_E2E_MAX_MS:
            violations.append(
                f"❌ E2E target ({settings.PERF_E2E_TARGET_MS}ms) must be "
                f"less than E2E maximum ({settings.PERF_E2E_MAX_MS}ms)"
            )
        else:
            print(f"  ✅ E2E target < maximum: {settings.PERF_E2E_TARGET_MS}ms < "
                  f"{settings.PERF_E2E_MAX_MS}ms")

        # Rule 3: STT partial must be less than STT final
        if settings.PERF_STT_FIRST_PARTIAL_MS >= settings.PERF_STT_FINAL_RESULT_MS:
            violations.append(
                f"❌ STT first partial ({settings.PERF_STT_FIRST_PARTIAL_MS}ms) "
                f"must be < STT final ({settings.PERF_STT_FINAL_RESULT_MS}ms)"
            )
        else:
            print(f"  ✅ STT partial < final: {settings.PERF_STT_FIRST_PARTIAL_MS}ms < "
                  f"{settings.PERF_STT_FINAL_RESULT_MS}ms")

        # Rule 4: LLM first token must be less than response avg
        if settings.PERF_LLM_FIRST_TOKEN_MS >= settings.PERF_LLM_RESPONSE_AVG_MS:
            violations.append(
                f"❌ LLM first token ({settings.PERF_LLM_FIRST_TOKEN_MS}ms) "
                f"must be < response avg ({settings.PERF_LLM_RESPONSE_AVG_MS}ms)"
            )
        else:
            print(f"  ✅ LLM first token < response avg: "
                  f"{settings.PERF_LLM_FIRST_TOKEN_MS}ms < "
                  f"{settings.PERF_LLM_RESPONSE_AVG_MS}ms")

        # Rule 5: TTS first chunk must be less than TTS complete
        if settings.PERF_TTS_FIRST_CHUNK_MS >= settings.PERF_TTS_COMPLETE_MS:
            violations.append(
                f"❌ TTS first chunk ({settings.PERF_TTS_FIRST_CHUNK_MS}ms) "
                f"must be < TTS complete ({settings.PERF_TTS_COMPLETE_MS}ms)"
            )
        else:
            print(f"  ✅ TTS first chunk < complete: "
                  f"{settings.PERF_TTS_FIRST_CHUNK_MS}ms < "
                  f"{settings.PERF_TTS_COMPLETE_MS}ms")

        # Rule 6: DB simple must be less than complex
        if settings.PERF_DB_SIMPLE_QUERY_MS >= settings.PERF_DB_COMPLEX_QUERY_MS:
            violations.append(
                f"❌ DB simple query ({settings.PERF_DB_SIMPLE_QUERY_MS}ms) "
                f"must be < complex ({settings.PERF_DB_COMPLEX_QUERY_MS}ms)"
            )
        else:
            print(f"  ✅ DB simple < complex: "
                  f"{settings.PERF_DB_SIMPLE_QUERY_MS}ms < "
                  f"{settings.PERF_DB_COMPLEX_QUERY_MS}ms")

        # Rule 7: Memory retrieval must be within context enrichment budget
        if settings.PERF_MEMORY_RETRIEVAL_MS >= settings.PERF_CONTEXT_ENRICHMENT_MS:
            violations.append(
                f"❌ Memory retrieval ({settings.PERF_MEMORY_RETRIEVAL_MS}ms) "
                f"must be < context enrichment ({settings.PERF_CONTEXT_ENRICHMENT_MS}ms)"
            )
        else:
            print(f"  ✅ Memory retrieval < context enrichment: "
                  f"{settings.PERF_MEMORY_RETRIEVAL_MS}ms < "
                  f"{settings.PERF_CONTEXT_ENRICHMENT_MS}ms")

        return len(violations) == 0, violations

    except Exception as e:
        return False, [f"❌ Config load failed: {e}"]


def generate_budget_table() -> str:
    """Generate a markdown budget summary table."""
    try:
        from app.config import get_settings
        s = get_settings()

        rows = [
            ("VAD", "Frame Processing", s.PERF_VAD_MAX_LATENCY_MS, "ONNX inference"),
            ("STT", "First Partial", s.PERF_STT_FIRST_PARTIAL_MS, "After speech_start"),
            ("STT", "Final Transcript", s.PERF_STT_FINAL_RESULT_MS, "After speech_end"),
            ("LLM", "Prompt Build", s.PERF_LLM_PROMPT_BUILD_MS, "Pure string ops"),
            ("LLM", "First Token", s.PERF_LLM_FIRST_TOKEN_MS, "Gemini streaming"),
            ("LLM", "Full Response", s.PERF_LLM_RESPONSE_AVG_MS, "Average"),
            ("TTS", "First Audio Chunk", s.PERF_TTS_FIRST_CHUNK_MS, "Sentence synthesis"),
            ("TTS", "Complete", s.PERF_TTS_COMPLETE_MS, "Full question"),
            ("E2E", "Target Latency", s.PERF_E2E_TARGET_MS, "P95 goal"),
            ("E2E", "Maximum Latency", s.PERF_E2E_MAX_MS, "P99 limit"),
            ("WS", "Connection", s.PERF_WS_CONNECT_MS, "Handshake"),
            ("WS", "Serialization", s.PERF_WS_SERIALIZE_MS, "JSON + framing"),
            ("DB", "Simple Query", s.PERF_DB_SIMPLE_QUERY_MS, "By primary key"),
            ("DB", "Complex Query", s.PERF_DB_COMPLEX_QUERY_MS, "With joins"),
            ("Cache", "Memory Retrieval", s.PERF_MEMORY_RETRIEVAL_MS, "Redis LRANGE"),
            ("Cache", "Context Enrichment", s.PERF_CONTEXT_ENRICHMENT_MS, "Parallel reads"),
        ]

        lines = [
            "| Component | Operation | Budget (ms) | Notes |",
            "|-----------|-----------|-------------|-------|",
        ]
        for comp, op, budget, notes in rows:
            lines.append(f"| {comp} | {op} | ≤{budget}ms | {notes} |")

        return "\n".join(lines)

    except Exception:
        return "Unable to generate table — config load failed"


def main():
    print("=" * 80)
    print("PERFORMANCE BUDGET CHECKER")
    print("=" * 80)
    print()

    print("Validating budget consistency...")
    print()
    passed, violations = check_budget_consistency()
    print()

    print("Performance Budget Table:")
    print()
    print(generate_budget_table())
    print()

    print("=" * 80)
    if passed:
        print("✅ ALL BUDGET CHECKS PASSED")
        print()
        print("  Budgets are internally consistent and achievable.")
        print("  Use docs/performance/PERFORMANCE_BUDGET.md for full specification.")
        sys.exit(0)
    else:
        print(f"❌ BUDGET CHECK FAILED — {len(violations)} violation(s)")
        print()
        for v in violations:
            print(f"  {v}")
        print()
        print("  Fix budget values in app/config.py (PERF_* fields)")
        sys.exit(1)


if __name__ == "__main__":
    main()
