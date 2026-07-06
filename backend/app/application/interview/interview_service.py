"""
Interview Orchestration Service - Component 14

Main orchestrator integrating all 13 components.

Responsibilities:
  - Receive transcripts from Phase 9
  - Orchestrate state transitions
  - Manage question flow
  - Call Phase 10 LLM Intelligence Layer
  - Build context for LLM
  - Process LLM responses
  - Trigger evaluations
  - Publish events
  - Track metrics
  - Monitor performance
  - Return responses to Phase 12 (TTS)

This is the CORE ENTRY POINT for interview orchestration.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from .config import InterviewConfig
from .context_builder import ContextBuilder, LLMContextPayload
from .decision_engine import DecisionEngine, DecisionInput
from .difficulty_engine import DifficultyEngine
from .evaluation_trigger import EvaluationTriggerManager, EvaluationEvent
from .events import InterviewEventBus, get_event_bus
from .exceptions import (
    InterviewException,
    InvalidStateTransition,
    SessionNotFound,
)
from .followup import FollowUpEngine
from .memory import InterviewMemory
from .metrics import InterviewMetricsCollector, get_metrics_collector
from .models import (
    CandidateProfile,
    InterviewContext,
    InterviewDecision,
    InterviewResponse,
    InterviewSession,
    InterviewState,
    InterviewType,
    QAPair,
)
from .performance import PerformanceMonitor, get_performance_monitor
from .question_engine import QuestionEngine
from .session_manager import SessionManager
from .state_machine import InterviewStateMachine
from .topic_manager import TopicManager

logger = logging.getLogger(__name__)


class InterviewService:
    """
    Main interview orchestration service.
    
    Integrates all 13 components to orchestrate interview flow:
      1. State Machine
      2. Session Manager
      3. Decision Engine
      4. Question Engine
      5. Topic Manager
      6. Difficulty Engine
      7. Memory
      8. Context Builder
      9. Follow-up Engine
      10. Evaluation Trigger
      11. Metrics Collector
      12. Performance Monitor
      13. Event Bus
    
    External dependencies:
      - Phase 10 (LLM Intelligence Layer) for LLM calls
      - Phase 9 (STT) provides transcripts
      - Phase 12 (TTS) receives responses
    """

    def __init__(
        self,
        config: Optional[InterviewConfig] = None,
        llm_client: Optional[object] = None,
    ) -> None:
        """
        Initialize orchestration service.
        
        Args:
            config: Interview configuration
            llm_client: Phase 10 LLM Intelligence Layer client
        """
        self.config = config or InterviewConfig()
        self.llm_client = llm_client  # Phase 10
        
        # Initialize all components
        self.state_machine = InterviewStateMachine()
        self.session_manager = SessionManager(config=self.config)
        self.decision_engine = DecisionEngine(config=self.config)
        self.question_engine = QuestionEngine(config=self.config)
        self.topic_manager = TopicManager(config=self.config)
        self.difficulty_engine = DifficultyEngine(config=self.config)
        self.context_builder = ContextBuilder(config=self.config)
        self.followup_engine = FollowUpEngine(config=self.config)
        self.eval_trigger = EvaluationTriggerManager(config=self.config)
        
        # Singletons
        self.metrics = get_metrics_collector()
        self.performance = get_performance_monitor()
        self.events = get_event_bus()
        
        # Per-session memories
        self._memories: dict[str, InterviewMemory] = {}
        
        logger.info("InterviewService initialized with all 13 components")

    async def create_interview(
        self,
        candidate: CandidateProfile,
        interview_type: InterviewType,
        duration_minutes: Optional[int] = None,
        topics: Optional[list[str]] = None,
    ) -> InterviewSession:
        """
        Create a new interview session.
        
        Args:
            candidate: Candidate profile
            interview_type: Type of interview
            duration_minutes: Override default duration
            topics: Override default topics
        
        Returns:
            Created interview session
        """
        session = await self.session_manager.create_session(
            candidate=candidate,
            interview_type=interview_type,
            duration_minutes=duration_minutes,
            topics=topics,
        )
        
        # Initialize memory
        self._memories[session.session_id] = InterviewMemory(
            session_id=session.session_id,
            max_pairs=self.config.INTERVIEW_MAX_QUESTIONS * 2,
        )
        
        logger.info(f"Created interview {session.session_id} for {candidate.name}")
        return session

    async def start_interview(self, session_id: str) -> InterviewResponse:
        """
        Start an interview session.
        
        Transitions: CREATED → INITIALIZING → WAITING_FOR_CANDIDATE
        
        Args:
            session_id: Interview session ID
        
        Returns:
            Initial greeting response
        """
        perf_start = time.perf_counter()
        
        try:
            # Start session
            session = await self.session_manager.start_session(session_id)
            
            # Publish event
            await self.events.interview_started(
                session_id=session_id,
                interview_type=session.interview_type.value,
                total_topics=len(session.topics),
            )
            
            # Generate greeting
            greeting = self._build_greeting(session)
            
            response = InterviewResponse(
                session_id=session_id,
                text=greeting,
                action="start",
                state=session.state,
            )
            
            # Record metrics
            latency_ms = (time.perf_counter() - perf_start) * 1000
            await self.performance.record_orchestration_latency(latency_ms)
            
            logger.info(f"Interview {session_id} started (latency: {latency_ms:.1f}ms)")
            return response
        
        except Exception as e:
            logger.error(f"Failed to start interview {session_id}: {e}")
            raise

    async def process_transcript(
        self,
        session_id: str,
        transcript: str,
        stt_latency_ms: float = 0.0,
    ) -> InterviewResponse:
        """
        MAIN ENTRY POINT: Process candidate transcript and orchestrate next action.
        
        Flow:
          1. Load session
          2. Record transcript in memory
          3. Make decision (Decision Engine)
          4. Execute decision:
             - Ask follow-up
             - Ask new question
             - Change topic
             - End interview
          5. Build context for LLM (Context Builder)
          6. Call Phase 10 LLM Intelligence Layer
          7. Process LLM response
          8. Update state
          9. Trigger evaluation if needed
          10. Update metrics
          11. Publish events
          12. Return response to Phase 12 (TTS)
        
        Args:
            session_id: Interview session ID
            transcript: Candidate's spoken answer (from Phase 9 STT)
            stt_latency_ms: STT processing latency
        
        Returns:
            InterviewResponse with next question/action
        """
        perf_start = time.perf_counter()
        
        try:
            # 1. Load session
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise SessionNotFound(session_id)
            
            memory = self._memories.get(session_id)
            if not memory:
                raise InterviewException(f"Memory not found for session {session_id}")
            
            logger.info(f"Processing transcript for {session_id}: {transcript[:100]}")
            
            # Record STT latency
            await self.metrics.record_stt_latency(session_id, stt_latency_ms)
            
            # 2. Record answer in memory
            if session.current_question:
                qa_pair = QAPair(
                    question=session.current_question,
                    answer=transcript,
                    topic=session.current_topic.name if session.current_topic else "",
                    difficulty=session.difficulty,
                )
                await memory.add_qa_pair(qa_pair)
                await self.metrics.record_question_answered(session_id, 0.0)  # Duration tracked elsewhere
            
            # 3. Make decision
            decision_input = DecisionInput(
                session=session,
                current_transcript=transcript,
                conversation_history=memory.qa_pairs,
                current_topic=session.current_topic.name if session.current_topic else "",
                remaining_minutes=session.remaining_minutes,
            )
            
            decision = await self.decision_engine.decide(decision_input)
            logger.info(f"Decision: {decision.decision_type.value} - {decision.reason}")
            
            # 4. Execute decision
            response_text = ""
            action = ""
            
            if decision.decision_type == InterviewDecision.ASK_FOLLOWUP:
                response_text, action = await self._handle_followup(session, transcript, memory)
            
            elif decision.decision_type == InterviewDecision.ASK_NEW_QUESTION:
                response_text, action = await self._handle_new_question(session, memory)
            
            elif decision.decision_type == InterviewDecision.MOVE_TOPIC:
                response_text, action = await self._handle_topic_change(session, memory)
            
            elif decision.decision_type == InterviewDecision.END_INTERVIEW:
                response_text, action = await self._handle_end_interview(session)
            
            elif decision.decision_type == InterviewDecision.CLARIFY:
                response_text = "Could you please clarify your answer? I didn't quite understand."
                action = "clarify"
            
            elif decision.decision_type == InterviewDecision.REPEAT_QUESTION:
                response_text = f"Let me repeat: {session.current_question}"
                action = "repeat"
            
            else:
                response_text = "I'm not sure how to proceed. Let me ask a different question."
                action = "fallback"
            
            # 5-7. Build context and call LLM (if needed for question generation)
            # NOTE: LLM call is delegated to Phase 10
            
            # 8. Update state
            # State transitions handled in individual handlers
            
            # 9. Trigger evaluation if needed
            await self._check_evaluation(session, memory)
            
            # 10. Record orchestration latency
            latency_ms = (time.perf_counter() - perf_start) * 1000
            await self.performance.record_orchestration_latency(latency_ms)
            await self.metrics.record_orchestration_latency(session_id, latency_ms)
            
            # 11. Events published in handlers
            
            # 12. Return response
            response = InterviewResponse(
                session_id=session_id,
                text=response_text,
                action=action,
                decision=decision,
                state=session.state,
            )
            
            logger.info(
                f"Orchestration complete for {session_id} "
                f"(latency: {latency_ms:.1f}ms, action: {action})"
            )
            
            return response
        
        except Exception as e:
            logger.error(f"Error processing transcript for {session_id}: {e}")
            raise

    async def _handle_followup(
        self,
        session: InterviewSession,
        transcript: str,
        memory: InterviewMemory,
    ) -> tuple[str, str]:
        """Handle follow-up question."""
        followup = await self.followup_engine.generate(
            previous_answer=transcript,
            topic=session.current_topic.name if session.current_topic else "",
            difficulty=session.difficulty.value,
        )
        
        session.current_followup_count += 1
        await self.metrics.record_followup_asked(session.session_id)
        
        await self.events.followup_requested(
            session_id=session.session_id,
            followup_type=followup.followup_type.value,
            reason="Candidate answer needs elaboration",
        )
        
        return followup.text, "ask_followup"

    async def _handle_new_question(
        self,
        session: InterviewSession,
        memory: InterviewMemory,
    ) -> tuple[str, str]:
        """Handle new question from same topic."""
        # Build context for LLM
        context_payload = await self.context_builder.build(
            session=session,
            conversation_history=memory.qa_pairs,
            current_decision="ask_new_question",
        )
        
        # Call Phase 10 LLM Intelligence Layer
        llm_response = await self._call_llm(context_payload)
        
        # Extract question from LLM response
        question = self._extract_question(llm_response)
        
        session.current_question = question
        session.current_question_number += 1
        session.current_followup_count = 0
        
        await self.metrics.record_question_asked(session.session_id)
        
        await self.events.question_asked(
            session_id=session.session_id,
            question=question,
            topic=session.current_topic.name if session.current_topic else "",
            difficulty=session.difficulty.value,
        )
        
        return question, "ask_question"

    async def _handle_topic_change(
        self,
        session: InterviewSession,
        memory: InterviewMemory,
    ) -> tuple[str, str]:
        """Handle topic change."""
        current_topic_name = session.current_topic.name if session.current_topic else None
        
        # Mark current topic complete
        if session.current_topic:
            await self.topic_manager.mark_complete(
                session.session_id,
                session.current_topic.topic_id,
            )
            await self.metrics.record_topic_completed(session.session_id)
        
        # Get next topic
        next_topic = await self.topic_manager.get_next_topic(
            session.session_id,
            session.topics,
        )
        
        if not next_topic:
            # No more topics, end interview
            return await self._handle_end_interview(session)
        
        # Update session
        session.current_topic_index = session.topics.index(next_topic)
        session.current_question_number += 1
        session.current_followup_count = 0
        
        # Generate first question for new topic
        context_payload = await self.context_builder.build(
            session=session,
            conversation_history=memory.qa_pairs,
            current_decision="move_topic",
        )
        
        llm_response = await self._call_llm(context_payload)
        question = self._extract_question(llm_response)
        
        session.current_question = question
        
        await self.events.topic_changed(
            session_id=session.session_id,
            from_topic=current_topic_name,
            to_topic=next_topic.name,
        )
        
        transition = f"Let's move to {next_topic.display_name}. {question}"
        return transition, "change_topic"

    async def _handle_end_interview(
        self,
        session: InterviewSession,
    ) -> tuple[str, str]:
        """Handle interview completion."""
        await self.session_manager.complete_session(session.session_id)
        
        await self.events.interview_completed(
            session_id=session.session_id,
            total_questions=session.stats.total_questions,
            total_topics=session.stats.topics_completed,
            duration_minutes=session.elapsed_seconds / 60,
        )
        
        closing = (
            f"Thank you for your time! We've completed the interview. "
            f"You answered {session.stats.questions_answered} questions "
            f"across {session.stats.topics_completed} topics. "
            f"You'll receive feedback shortly."
        )
        
        return closing, "end_interview"

    async def _check_evaluation(
        self,
        session: InterviewSession,
        memory: InterviewMemory,
    ) -> None:
        """Check if evaluation should be triggered."""
        should_evaluate = await self.eval_trigger.check_after_answer(
            session=session,
            conversation_history=memory.qa_pairs,
        )
        
        if should_evaluate:
            await self.events.evaluation_triggered(
                session_id=session.session_id,
                trigger_reason="after_answer",
            )
            logger.info(f"Evaluation triggered for {session.session_id}")

    async def _call_llm(self, context: LLMContextPayload) -> str:
        """
        Call Phase 10 LLM Intelligence Layer.
        
        Args:
            context: LLM context payload
        
        Returns:
            LLM response text
        """
        llm_start = time.perf_counter()
        
        try:
            if not self.llm_client:
                # Fallback for testing
                return "What is your approach to solving this problem?"
            
            # Call Phase 10 LLM client
            response = await self.llm_client.generate(
                system_prompt=context.system_prompt,
                conversation_history=context.conversation_history,
                user_message=context.user_prompt,
            )
            
            llm_latency_ms = (time.perf_counter() - llm_start) * 1000
            await self.metrics.record_llm_latency(context.session_id, llm_latency_ms)
            
            logger.info(f"LLM call completed (latency: {llm_latency_ms:.1f}ms)")
            return response
        
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return "Can you tell me more about your experience?"

    def _extract_question(self, llm_response: str) -> str:
        """Extract question from LLM response."""
        # Simple extraction, can be enhanced
        lines = llm_response.strip().split("\n")
        for line in lines:
            if line.strip() and "?" in line:
                return line.strip()
        return llm_response.strip()

    def _build_greeting(self, session: InterviewSession) -> str:
        """Build interview greeting."""
        candidate_name = session.candidate.name if session.candidate else "there"
        interview_type = session.interview_type.value.replace("_", " ").title()
        
        return (
            f"Hello {candidate_name}! Welcome to your {interview_type} interview. "
            f"This interview will last approximately {session.duration_minutes} minutes "
            f"and cover {len(session.topics)} topics. "
            f"Let's begin whenever you're ready."
        )

    async def pause_interview(self, session_id: str, reason: str = "user_request") -> None:
        """Pause an active interview."""
        await self.session_manager.pause_session(session_id)
        await self.events.interview_paused(session_id, reason)
        logger.info(f"Interview {session_id} paused: {reason}")

    async def resume_interview(self, session_id: str) -> None:
        """Resume a paused interview."""
        await self.session_manager.resume_session(session_id)
        await self.events.interview_resumed(session_id)
        logger.info(f"Interview {session_id} resumed")

    async def cancel_interview(self, session_id: str, reason: str = "user_request") -> None:
        """Cancel an interview."""
        await self.session_manager.cancel_session(session_id)
        await self.events.interview_cancelled(session_id, reason)
        logger.info(f"Interview {session_id} cancelled: {reason}")

    async def get_session_status(self, session_id: str) -> dict:
        """Get comprehensive session status."""
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise SessionNotFound(session_id)
        
        metrics = await self.metrics.get_metrics(session_id)
        
        return {
            "session": session.to_dict(),
            "metrics": metrics.to_dict() if metrics else {},
            "memory_size": len(self._memories.get(session_id, InterviewMemory(session_id)).qa_pairs),
        }

    async def get_performance_report(self) -> dict:
        """Get overall performance report."""
        active_sessions = await self.session_manager.count_active_sessions()
        
        perf_report = await self.performance.get_performance_report()
        aggregate_metrics = await self.metrics.get_aggregate_metrics()
        
        return {
            "performance": perf_report,
            "aggregate_metrics": aggregate_metrics,
            "active_sessions": active_sessions,
        }
