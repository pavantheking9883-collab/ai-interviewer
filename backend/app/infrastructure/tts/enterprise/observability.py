"""
Enterprise Observability

Implements comprehensive observability stack:
  - OpenTelemetry tracing
  - Prometheus metrics
  - Structured logging
  - Distributed tracing
  - Correlation IDs
  - Span tracking
"""

from __future__ import annotations

import contextvars
import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Context variables for distributed tracing
request_id_var = contextvars.ContextVar('request_id', default=None)
span_id_var = contextvars.ContextVar('span_id', default=None)
trace_id_var = contextvars.ContextVar('trace_id', default=None)


@dataclass
class Span:
    """OpenTelemetry-compatible span."""
    
    name: str
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    start_time: float = 0.0
    end_time: Optional[float] = None
    attributes: dict = None
    events: list = None
    status: str = "UNSET"
    
    def __post_init__(self):
        if self.attributes is None:
            self.attributes = {}
        if self.events is None:
            self.events = []
        if not self.start_time:
            self.start_time = time.time()
    
    def end(self, status: str = "OK") -> None:
        """End span."""
        self.end_time = time.time()
        self.status = status
    
    @property
    def duration_ms(self) -> float:
        """Get span duration."""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return (time.time() - self.start_time) * 1000
    
    def add_event(self, name: str, attributes: Optional[dict] = None) -> None:
        """Add event to span."""
        event = {
            "name": name,
            "timestamp": time.time(),
            "attributes": attributes or {},
        }
        self.events.append(event)
    
    def set_attribute(self, key: str, value: Any) -> None:
        """Set span attribute."""
        self.attributes[key] = value


class ObservabilityEngine:
    """
    Enterprise observability engine with OpenTelemetry and Prometheus.
    """
    
    def __init__(self):
        """Initialize observability engine."""
        self._spans: dict[str, Span] = {}
        self._metrics: dict[str, Any] = {}
        self._active_spans: dict[str, str] = {}  # session_id -> span_id
        
        logger.info("ObservabilityEngine initialized")
    
    def create_trace(self) -> str:
        """
        Create new trace.
        
        Returns:
            Trace ID
        """
        trace_id = str(uuid.uuid4())
        trace_id_var.set(trace_id)
        
        logger.debug(f"Trace created: {trace_id}")
        return trace_id
    
    def create_span(
        self,
        name: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[dict] = None,
    ) -> Span:
        """
        Create new span.
        
        Args:
            name: Span name
            parent_span_id: Optional parent span ID
            attributes: Optional span attributes
        
        Returns:
            Span object
        """
        trace_id = trace_id_var.get() or str(uuid.uuid4())
        span_id = str(uuid.uuid4())
        
        span = Span(
            name=name,
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            attributes=attributes or {},
        )
        
        self._spans[span_id] = span
        
        logger.debug(
            f"Span created: {name} "
            f"(trace={trace_id}, span={span_id})"
        )
        
        return span
    
    def end_span(self, span: Span, status: str = "OK") -> None:
        """
        End span and record metrics.
        
        Args:
            span: Span to end
            status: Span status (OK, ERROR, INTERNAL)
        """
        span.end(status=status)
        
        logger.debug(
            f"Span ended: {span.name} "
            f"(duration={span.duration_ms:.1f}ms, status={status})"
        )
        
        # Record as metric
        self._record_span_metric(span)
    
    def _record_span_metric(self, span: Span) -> None:
        """Record span metrics."""
        metric_key = f"span.{span.name}.duration_ms"
        
        if metric_key not in self._metrics:
            self._metrics[metric_key] = {
                "samples": [],
                "count": 0,
                "sum": 0.0,
            }
        
        self._metrics[metric_key]["samples"].append(span.duration_ms)
        self._metrics[metric_key]["count"] += 1
        self._metrics[metric_key]["sum"] += span.duration_ms
    
    def get_structured_log_context(self) -> dict:
        """Get structured logging context."""
        return {
            "trace_id": trace_id_var.get(),
            "span_id": span_id_var.get(),
            "request_id": request_id_var.get(),
        }
    
    def log_with_context(
        self,
        level: int,
        message: str,
        **kwargs,
    ) -> None:
        """Log with full context."""
        context = self.get_structured_log_context()
        log_data = {
            "message": message,
            "level": logging.getLevelName(level),
            **context,
            **kwargs,
        }
        
        logger.log(level, str(log_data))
    
    def get_span(self, span_id: str) -> Optional[Span]:
        """Get span by ID."""
        return self._spans.get(span_id)
    
    def get_trace_spans(self, trace_id: str) -> list[Span]:
        """Get all spans in trace."""
        return [s for s in self._spans.values() if s.trace_id == trace_id]
    
    def get_prometheus_metrics(self) -> dict:
        """
        Get Prometheus-compatible metrics.
        
        Returns:
            Dictionary of metrics suitable for Prometheus export
        """
        prometheus_metrics = {}
        
        for metric_name, metric_data in self._metrics.items():
            if metric_data["count"] > 0:
                avg_duration = metric_data["sum"] / metric_data["count"]
                
                prometheus_metrics[metric_name] = {
                    "type": "histogram",
                    "value": avg_duration,
                    "labels": {
                        "unit": "ms",
                    },
                }
        
        return prometheus_metrics
    
    def export_trace_as_jaeger(self, trace_id: str) -> dict:
        """
        Export trace in Jaeger format.
        
        Args:
            trace_id: Trace ID to export
        
        Returns:
            Jaeger-compatible trace data
        """
        spans = self.get_trace_spans(trace_id)
        
        jaeger_spans = []
        for span in spans:
            jaeger_span = {
                "traceID": trace_id,
                "spanID": span.span_id,
                "parentSpanID": span.parent_span_id or "",
                "operationName": span.name,
                "startTime": int(span.start_time * 1_000_000),  # microseconds
                "duration": int(span.duration_ms * 1000),  # microseconds
                "tags": [
                    {"key": k, "value": v}
                    for k, v in span.attributes.items()
                ],
                "logs": [
                    {
                        "timestamp": int(e["timestamp"] * 1_000_000),
                        "fields": [
                            {"key": k, "value": v}
                            for k, v in e["attributes"].items()
                        ],
                    }
                    for e in span.events
                ],
            }
            jaeger_spans.append(jaeger_span)
        
        return {
            "traceID": trace_id,
            "spans": jaeger_spans,
        }
    
    def get_service_health(self) -> dict:
        """Get service health metrics."""
        total_spans = len(self._spans)
        error_spans = sum(
            1 for s in self._spans.values() if s.status == "ERROR"
        )
        
        return {
            "status": "healthy" if error_spans == 0 else "degraded",
            "total_spans": total_spans,
            "error_spans": error_spans,
            "error_rate": (error_spans / total_spans * 100) if total_spans > 0 else 0,
        }


# Global observability engine singleton
_observability_engine: Optional[ObservabilityEngine] = None


def get_observability_engine() -> ObservabilityEngine:
    """Get global observability engine singleton."""
    global _observability_engine
    if _observability_engine is None:
        _observability_engine = ObservabilityEngine()
    return _observability_engine
