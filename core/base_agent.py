"""
Abstract base class for all agents in the system implementing Microsoft's reference architecture patterns.

This module provides the foundational agent framework with capability management,
state management, episodic memory interface, and performance monitoring.
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Union
from typing_extensions import Protocol

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)


class AgentStatus(str, Enum):
    """Agent operational status."""
    OFFLINE = "offline"
    INITIALIZING = "initializing"
    READY = "ready"
    BUSY = "busy"
    DEGRADED = "degraded"
    ERROR = "error"


class CapabilityType(str, Enum):
    """Types of agent capabilities."""
    SKILL = "skill"           # Specific skill (e.g., "text_analysis")
    TOOL = "tool"             # Tool usage (e.g., "pdf_parser")
    DOMAIN = "domain"         # Domain expertise (e.g., "legal_analysis")
    PROCESS = "process"       # Process management (e.g., "workflow_orchestration")


@dataclass
class Capability:
    """Represents an agent capability with metadata."""
    name: str
    type: CapabilityType
    description: str
    version: str = "1.0.0"
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    cost_profile: Dict[str, float] = field(default_factory=dict)
    performance_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class AgentCard:
    """A2A Protocol standard agent capability card."""
    id: str
    name: str
    description: str
    capabilities: List[Capability]
    version: str
    status: AgentStatus
    resource_requirements: Dict[str, Any]
    communication_protocols: List[str]
    location: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AgentConfig:
    """Configuration for agent initialization."""
    agent_id: str
    name: str
    description: str
    capabilities: List[Capability]
    orchestrator_url: str
    registry_url: str
    memory_backend_url: Optional[str] = None
    max_concurrent_tasks: int = 5
    heartbeat_interval: int = 30
    timeout_seconds: int = 300
    retry_attempts: int = 3
    log_level: str = "INFO"


@dataclass
class AgentState:
    """Agent state for checkpointing and recovery."""
    agent_id: str
    status: AgentStatus
    current_tasks: List[str]
    performance_metrics: Dict[str, float]
    memory_usage: Dict[str, Any]
    last_checkpoint: datetime
    version: str


@dataclass
class AgentMetrics:
    """Performance metrics for the agent."""
    total_tasks_processed: int = 0
    successful_tasks: int = 0
    failed_tasks: int = 0
    average_response_time: float = 0.0
    total_cost: float = 0.0
    uptime_seconds: float = 0.0
    last_activity: datetime = field(default_factory=datetime.utcnow)
    capability_usage: Dict[str, int] = field(default_factory=dict)


@dataclass
class AgentMessage:
    """Message structure for inter-agent communication."""
    id: str
    type: str
    sender: str
    recipient: str
    timestamp: datetime
    conversation_id: str
    in_reply_to: Optional[str] = None
    content: Dict[str, Any]
    signature: Optional[str] = None


@dataclass
class AgentResponse:
    """Response structure for agent messages."""
    message_id: str
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    confidence: float = 1.0
    cost: float = 0.0
    execution_time: float = 0.0


@dataclass
class CapabilityRequirement:
    """Requirement specification for agent capabilities."""
    capability_name: str
    min_confidence: float = 0.7
    required_parameters: List[str] = field(default_factory=list)
    preferred_agents: List[str] = field(default_factory=list)
    cost_constraints: Optional[Dict[str, float]] = None


@dataclass
class NegotiationResult:
    """Result of capability negotiation."""
    success: bool
    selected_agent: Optional[str] = None
    confidence: float = 0.0
    cost: float = 0.0
    estimated_time: float = 0.0
    alternatives: List[str] = field(default_factory=list)


@dataclass
class AgentError:
    """Error information for agent operations."""
    error_type: str
    message: str
    context: Dict[str, Any]
    timestamp: datetime
    severity: str = "medium"
    recoverable: bool = True


@dataclass
class ErrorRecovery:
    """Recovery action for agent errors."""
    action: str
    success: bool
    recovery_time: float
    new_status: AgentStatus
    notes: Optional[str] = None


@dataclass
class Episode:
    """Episodic memory entry for learning."""
    episode_id: str
    task: Dict[str, Any]
    actions: List[Dict[str, Any]]
    outcome: Dict[str, Any]
    performance_metrics: Dict[str, float]
    learned_patterns: List[str]
    confidence_score: float
    timestamp: datetime


@dataclass
class LearningOutcome:
    """Outcome of learning from an episode."""
    success: bool
    new_capabilities: List[Capability]
    improved_patterns: List[str]
    confidence_boost: float
    learning_time: float


class EpisodicMemoryInterface(Protocol):
    """Protocol for episodic memory operations."""
    
    async def store_episode(self, episode: Episode) -> bool:
        """Store an episode in memory."""
        ...
    
    async def retrieve_similar_episodes(
        self, 
        context: Dict[str, Any], 
        k: int = 5
    ) -> List[Episode]:
        """Retrieve similar episodes based on context."""
        ...
    
    async def update_agent_knowledge(
        self, 
        agent_id: str, 
        episode: Episode
    ) -> bool:
        """Update agent's knowledge base with episode."""
        ...


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system.
    
    Implements Microsoft's reference architecture patterns with:
    - Unique agent identity with capability cards
    - Bidirectional message passing interface
    - State management with event-sourced checkpointing
    - Performance self-monitoring
    - Episodic memory interface
    - Tool registration and discovery
    """
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.agent_id = config.agent_id
        self.name = config.name
        self.description = config.description
        self.capabilities = {cap.name: cap for cap in config.capabilities}
        self.status = AgentStatus.INITIALIZING
        self.current_tasks: Set[str] = set()
        self.metrics = AgentMetrics()
        self.start_time = datetime.utcnow()
        self.logger = structlog.get_logger(f"agent.{self.agent_id}")
        
        # Communication and orchestration
        self.orchestrator_url = config.orchestrator_url
        self.registry_url = config.registry_url
        
        # Memory and learning
        self.episodic_memory: Optional[EpisodicMemoryInterface] = None
        self.learned_patterns: Dict[str, float] = {}
        
        # State management
        self._state_lock = asyncio.Lock()
        self._task_semaphore = asyncio.Semaphore(config.max_concurrent_tasks)
        
        # Health monitoring
        self._health_check_task: Optional[asyncio.Task] = None
        self._last_heartbeat = datetime.utcnow()
        
        self.logger.info("Agent initialized", agent_id=self.agent_id, name=self.name)
    
    async def initialize(self) -> None:
        """Initialize the agent and register with orchestrator."""
        try:
            self.logger.info("Initializing agent", agent_id=self.agent_id)
            
            # Initialize episodic memory if configured
            if self.config.memory_backend_url:
                await self._initialize_memory()
            
            # Register capabilities with registry
            await self._register_with_registry()
            
            # Connect to orchestrator
            await self._connect_to_orchestrator()
            
            # Start health monitoring
            self._start_health_monitoring()
            
            self.status = AgentStatus.READY
            self.logger.info("Agent initialization complete", status=self.status)
            
        except Exception as e:
            self.logger.error("Agent initialization failed", error=str(e))
            self.status = AgentStatus.ERROR
            raise
    
    @abstractmethod
    async def process_message(self, message: AgentMessage) -> AgentResponse:
        """
        Process incoming messages from other agents or orchestrator.
        
        Args:
            message: The incoming message to process
            
        Returns:
            Response to the message
        """
        pass
    
    async def register_capabilities(self) -> AgentCard:
        """Generate and return agent capability card (A2A Protocol standard)."""
        return AgentCard(
            id=self.agent_id,
            name=self.name,
            description=self.description,
            capabilities=list(self.capabilities.values()),
            version="1.0.0",
            status=self.status,
            resource_requirements=self._get_resource_requirements(),
            communication_protocols=["a2a", "grpc", "http"],
            metadata={
                "start_time": self.start_time.isoformat(),
                "learned_patterns": list(self.learned_patterns.keys()),
                "total_tasks": self.metrics.total_tasks_processed
            }
        )
    
    async def checkpoint_state(self) -> AgentState:
        """Create checkpoint of current agent state."""
        async with self._state_lock:
            return AgentState(
                agent_id=self.agent_id,
                status=self.status,
                current_tasks=list(self.current_tasks),
                performance_metrics=self._get_performance_metrics(),
                memory_usage=self._get_memory_usage(),
                last_checkpoint=datetime.utcnow(),
                version="1.0.0"
            )
    
    async def restore_from_checkpoint(self, state: AgentState) -> None:
        """Restore agent state from checkpoint."""
        async with self._state_lock:
            self.status = state.status
            self.current_tasks = set(state.current_tasks)
            # Restore other state components as needed
            self.logger.info("State restored from checkpoint", checkpoint_time=state.last_checkpoint)
    
    async def update_from_episode(self, episode: Episode) -> LearningOutcome:
        """Update agent knowledge from episodic memory."""
        try:
            # Store episode in memory
            if self.episodic_memory:
                await self.episodic_memory.store_episode(episode)
            
            # Extract and learn patterns
            new_patterns = self._extract_patterns_from_episode(episode)
            
            # Update learned patterns
            for pattern, confidence in new_patterns.items():
                current_confidence = self.learned_patterns.get(pattern, 0.0)
                self.learned_patterns[pattern] = max(current_confidence, confidence)
            
            # Update capabilities based on learning
            improved_capabilities = await self._improve_capabilities_from_episode(episode)
            
            return LearningOutcome(
                success=True,
                new_capabilities=improved_capabilities,
                improved_patterns=list(new_patterns.keys()),
                confidence_boost=episode.confidence_score,
                learning_time=0.0  # Could track actual learning time
            )
            
        except Exception as e:
            self.logger.error("Failed to learn from episode", error=str(e))
            return LearningOutcome(
                success=False,
                new_capabilities=[],
                improved_patterns=[],
                confidence_boost=0.0,
                learning_time=0.0
            )
    
    def get_performance_metrics(self) -> AgentMetrics:
        """Get current performance metrics."""
        self.metrics.uptime_seconds = (datetime.utcnow() - self.start_time).total_seconds()
        return self.metrics
    
    async def negotiate_capability(
        self, 
        requirement: CapabilityRequirement
    ) -> NegotiationResult:
        """Negotiate capability requirements with other agents."""
        # Check if we can fulfill the requirement
        if requirement.capability_name in self.capabilities:
            cap = self.capabilities[requirement.capability_name]
            if cap.confidence >= requirement.min_confidence:
                return NegotiationResult(
                    success=True,
                    selected_agent=self.agent_id,
                    confidence=cap.confidence,
                    cost=cap.cost_profile.get("estimated_cost", 0.0),
                    estimated_time=cap.performance_metrics.get("avg_time", 0.0)
                )
        
        return NegotiationResult(success=False)
    
    async def handle_error(self, error: AgentError) -> ErrorRecovery:
        """Handle agent errors and attempt recovery."""
        self.logger.error("Agent error occurred", 
                         error_type=error.error_type,
                         message=error.message,
                         severity=error.severity)
        
        try:
            if error.recoverable:
                recovery_action = await self._determine_recovery_action(error)
                success = await self._execute_recovery_action(recovery_action)
                
                new_status = AgentStatus.READY if success else AgentStatus.DEGRADED
                
                return ErrorRecovery(
                    action=recovery_action,
                    success=success,
                    recovery_time=0.0,  # Could track actual recovery time
                    new_status=new_status,
                    notes=f"Recovery {'succeeded' if success else 'failed'}"
                )
            else:
                self.status = AgentStatus.ERROR
                return ErrorRecovery(
                    action="none",
                    success=False,
                    recovery_time=0.0,
                    new_status=AgentStatus.ERROR,
                    notes="Error not recoverable"
                )
                
        except Exception as e:
            self.logger.error("Error recovery failed", error=str(e))
            self.status = AgentStatus.ERROR
            return ErrorRecovery(
                action="failed",
                success=False,
                recovery_time=0.0,
                new_status=AgentStatus.ERROR,
                notes=f"Recovery failed: {str(e)}"
            )
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the agent."""
        self.logger.info("Shutting down agent", agent_id=self.agent_id)
        
        # Cancel health monitoring
        if self._health_check_task:
            self._health_check_task.cancel()
        
        # Complete current tasks
        if self.current_tasks:
            self.logger.info("Waiting for current tasks to complete", 
                           task_count=len(self.current_tasks))
            # Could implement graceful task completion here
        
        # Update status
        self.status = AgentStatus.OFFLINE
        self.logger.info("Agent shutdown complete")
    
    # Protected methods for subclasses
    
    async def _initialize_memory(self) -> None:
        """Initialize episodic memory backend."""
        # Implementation would depend on specific memory backend
        self.logger.info("Episodic memory initialized")
    
    async def _register_with_registry(self) -> None:
        """Register agent with the registry service."""
        # Implementation would register agent capabilities
        self.logger.info("Registered with agent registry")
    
    async def _connect_to_orchestrator(self) -> None:
        """Establish connection to orchestrator."""
        # Implementation would establish connection
        self.logger.info("Connected to orchestrator")
    
    def _start_health_monitoring(self) -> None:
        """Start health monitoring and heartbeat."""
        self._health_check_task = asyncio.create_task(self._health_monitor_loop())
    
    async def _health_monitor_loop(self) -> None:
        """Health monitoring loop."""
        while True:
            try:
                await asyncio.sleep(self.config.heartbeat_interval)
                await self._send_heartbeat()
                self._last_heartbeat = datetime.utcnow()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("Health monitoring error", error=str(e))
    
    async def _send_heartbeat(self) -> None:
        """Send heartbeat to orchestrator."""
        # Implementation would send heartbeat
        pass
    
    def _get_resource_requirements(self) -> Dict[str, Any]:
        """Get current resource requirements."""
        return {
            "cpu": "1000m",
            "memory": "2Gi",
            "gpu": "0",
            "concurrent_tasks": len(self.current_tasks)
        }
    
    def _get_performance_metrics(self) -> Dict[str, float]:
        """Get current performance metrics as dictionary."""
        metrics = self.get_performance_metrics()
        return {
            "total_tasks": metrics.total_tasks_processed,
            "success_rate": metrics.successful_tasks / max(metrics.total_tasks_processed, 1),
            "avg_response_time": metrics.average_response_time,
            "total_cost": metrics.total_cost,
            "uptime_seconds": metrics.uptime_seconds
        }
    
    def _get_memory_usage(self) -> Dict[str, Any]:
        """Get current memory usage information."""
        return {
            "learned_patterns": len(self.learned_patterns),
            "episode_count": 0,  # Would be implemented with actual memory backend
            "memory_size_bytes": 0
        }
    
    def _extract_patterns_from_episode(self, episode: Episode) -> Dict[str, float]:
        """Extract learnable patterns from episode."""
        patterns = {}
        for pattern in episode.learned_patterns:
            patterns[pattern] = episode.confidence_score
        return patterns
    
    async def _improve_capabilities_from_episode(self, episode: Episode) -> List[Capability]:
        """Improve agent capabilities based on episode learning."""
        improved = []
        
        # Analyze episode outcomes to improve capabilities
        if episode.outcome.get("success", False):
            for action in episode.actions:
                if "capability_used" in action:
                    cap_name = action["capability_used"]
                    if cap_name in self.capabilities:
                        cap = self.capabilities[cap_name]
                        # Improve confidence based on success
                        cap.confidence = min(1.0, cap.confidence + 0.1)
                        improved.append(cap)
        
        return improved
    
    async def _determine_recovery_action(self, error: AgentError) -> str:
        """Determine appropriate recovery action for error."""
        if error.error_type == "timeout":
            return "restart_task"
        elif error.error_type == "resource_exhaustion":
            return "reduce_concurrency"
        elif error.error_type == "capability_failure":
            return "fallback_capability"
        else:
            return "restart_agent"
    
    async def _execute_recovery_action(self, action: str) -> bool:
        """Execute recovery action."""
        try:
            if action == "restart_task":
                # Implementation would restart current task
                pass
            elif action == "reduce_concurrency":
                # Implementation would reduce concurrent task limit
                pass
            elif action == "fallback_capability":
                # Implementation would use fallback capability
                pass
            elif action == "restart_agent":
                # Implementation would restart agent
                pass
            
            return True
        except Exception as e:
            self.logger.error("Recovery action failed", action=action, error=str(e))
            return False
