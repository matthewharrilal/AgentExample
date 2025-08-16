"""
Centralized registry implementing service discovery patterns and A2A Protocol standards.

This registry manages agent registration, discovery, health monitoring, and capability
negotiation for the multi-agent orchestration system.
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from typing_extensions import Protocol

import structlog
from pydantic import BaseModel

from .base_agent import AgentCard, Capability, AgentStatus

logger = structlog.get_logger(__name__)


class RegistryStatus(str, Enum):
    """Registry operational status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DiscoveryMethod(str, Enum):
    """Methods for agent discovery."""
    CAPABILITY_BASED = "capability_based"
    SEMANTIC = "semantic"
    PERFORMANCE_WEIGHTED = "performance_weighted"
    COST_OPTIMIZED = "cost_optimized"
    AFFINITY_BASED = "affinity_based"


@dataclass
class CapabilityQuery:
    """Query for agent discovery based on capabilities."""
    required_capabilities: List[str]
    min_confidence: float = 0.7
    max_cost: Optional[float] = None
    preferred_domains: List[str] = field(default_factory=list)
    exclude_agents: List[str] = field(default_factory=list)
    discovery_method: DiscoveryMethod = DiscoveryMethod.CAPABILITY_BASED


@dataclass
class AgentMatch:
    """Result of agent discovery query."""
    agent: AgentCard
    match_score: float
    capability_overlap: List[str]
    cost_estimate: float
    estimated_response_time: float
    availability_score: float


@dataclass
class RankedAgent:
    """Agent ranked by capability match."""
    agent: AgentCard
    rank: int
    score: float
    match_details: Dict[str, Any]


@dataclass
class TeamComposition:
    """Recommended team composition for a task."""
    team_id: str
    agents: List[AgentCard]
    total_capabilities: Set[str]
    estimated_cost: float
    estimated_completion_time: timedelta
    load_balance_score: float
    confidence_score: float


@dataclass
class RegistrationResult:
    """Result of agent registration."""
    success: bool
    registration_token: Optional[str] = None
    agent_id: Optional[str] = None
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)


@dataclass
class HealthCheck:
    """Agent health check result."""
    agent_id: str
    status: AgentStatus
    response_time: float
    last_check: datetime
    error_count: int
    consecutive_failures: int


class HealthMonitor(Protocol):
    """Protocol for health monitoring operations."""
    
    async def check_agent_health(self, agent_id: str) -> HealthCheck:
        """Check health of a specific agent."""
        ...
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health status."""
        ...


class AgentRegistry:
    """
    Centralized registry for agent management and discovery.
    
    Core Features:
    - Agent card storage with semantic capability descriptions
    - Dynamic service discovery with capability-based queries
    - Version management for agent evolution
    - Health monitoring and circuit breaking
    - Load balancing across agent instances
    - Capability negotiation broker
    - Performance-based agent ranking
    - Tag-based agent grouping and filtering
    """
    
    def __init__(self, health_monitor: Optional[HealthMonitor] = None):
        self.health_monitor = health_monitor
        self.logger = structlog.get_logger("agent_registry")
        
        # Agent storage
        self.agents: Dict[str, AgentCard] = {}
        self.agent_capabilities: Dict[str, Set[str]] = {}
        self.agent_domains: Dict[str, List[str]] = {}
        
        # Performance tracking
        self.agent_performance: Dict[str, Dict[str, float]] = {}
        self.agent_load: Dict[str, float] = {}
        
        # Health monitoring
        self.health_status: Dict[str, HealthCheck] = {}
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        
        # Discovery cache
        self.discovery_cache: Dict[str, Tuple[List[AgentMatch], datetime]] = {}
        self.cache_ttl = timedelta(minutes=5)
        
        # Registry metadata
        self.status = RegistryStatus.HEALTHY
        self.total_registered_agents = 0
        self.last_cleanup = datetime.utcnow()
        
        # Start background tasks
        self._cleanup_task: Optional[asyncio.Task] = None
        self._health_monitoring_task: Optional[asyncio.Task] = None
        
        self._start_background_tasks()
        self.logger.info("Agent registry initialized")
    
    async def register(self, agent_card: AgentCard) -> RegistrationResult:
        """
        Register an agent with the registry.
        
        Args:
            agent_card: Agent capability card (A2A Protocol standard)
            
        Returns:
            Registration result with success status and token
        """
        try:
            agent_id = agent_card.id
            
            # Validate agent card
            validation_result = self._validate_agent_card(agent_card)
            if not validation_result["valid"]:
                return RegistrationResult(
                    success=False,
                    error_message=validation_result["error"]
                )
            
            # Check for duplicate registration
            if agent_id in self.agents:
                self.logger.warning("Agent already registered, updating", agent_id=agent_id)
                # Update existing registration
                await self._update_agent_registration(agent_card)
            else:
                # New registration
                await self._add_new_agent(agent_card)
            
            # Generate registration token
            registration_token = str(uuid.uuid4())
            
            # Initialize performance tracking
            self.agent_performance[agent_id] = {
                "success_rate": 1.0,
                "avg_response_time": 0.0,
                "total_requests": 0,
                "last_activity": datetime.utcnow().isoformat()
            }
            
            # Initialize load tracking
            self.agent_load[agent_id] = 0.0
            
            # Initialize health status
            self.health_status[agent_id] = HealthCheck(
                agent_id=agent_id,
                status=agent_card.status,
                response_time=0.0,
                last_check=datetime.utcnow(),
                error_count=0,
                consecutive_failures=0
            )
            
            self.total_registered_agents += 1
            
            self.logger.info("Agent registered successfully", 
                           agent_id=agent_id,
                           capabilities=[cap.name for cap in agent_card.capabilities])
            
            return RegistrationResult(
                success=True,
                registration_token=registration_token,
                agent_id=agent_id
            )
            
        except Exception as e:
            self.logger.error("Agent registration failed", 
                            agent_id=agent_card.id,
                            error=str(e))
            return RegistrationResult(
                success=False,
                error_message=f"Registration failed: {str(e)}"
            )
    
    async def discover(self, capability_query: CapabilityQuery) -> List[AgentMatch]:
        """
        Discover agents based on capability requirements.
        
        Args:
            capability_query: Query specifying required capabilities and constraints
            
        Returns:
            List of matching agents with scores
        """
        try:
            # Check cache first
            cache_key = self._generate_cache_key(capability_query)
            if cache_key in self.discovery_cache:
                cached_result, cache_time = self.discovery_cache[cache_key]
                if datetime.utcnow() - cache_time < self.cache_ttl:
                    self.logger.debug("Using cached discovery result", cache_key=cache_key)
                    return cached_result
            
            self.logger.info("Discovering agents", 
                           capabilities=capability_query.required_capabilities,
                           method=capability_query.discovery_method)
            
            # Filter agents by basic requirements
            candidate_agents = self._filter_candidates(capability_query)
            
            if not candidate_agents:
                self.logger.info("No agents found matching requirements")
                return []
            
            # Apply discovery method
            if capability_query.discovery_method == DiscoveryMethod.CAPABILITY_BASED:
                matches = await self._capability_based_discovery(candidate_agents, capability_query)
            elif capability_query.discovery_method == DiscoveryMethod.SEMANTIC:
                matches = await self._semantic_discovery(candidate_agents, capability_query)
            elif capability_query.discovery_method == DiscoveryMethod.PERFORMANCE_WEIGHTED:
                matches = await self._performance_weighted_discovery(candidate_agents, capability_query)
            elif capability_query.discovery_method == DiscoveryMethod.COST_OPTIMIZED:
                matches = await self._cost_optimized_discovery(candidate_agents, capability_query)
            elif capability_query.discovery_method == DiscoveryMethod.AFFINITY_BASED:
                matches = await self._affinity_based_discovery(candidate_agents, capability_query)
            else:
                matches = await self._capability_based_discovery(candidate_agents, capability_query)
            
            # Sort by match score
            matches.sort(key=lambda x: x.match_score, reverse=True)
            
            # Cache result
            self.discovery_cache[cache_key] = (matches, datetime.utcnow())
            
            self.logger.info("Discovery complete", 
                           matches_found=len(matches),
                           top_score=matches[0].match_score if matches else 0.0)
            
            return matches
            
        except Exception as e:
            self.logger.error("Agent discovery failed", error=str(e))
            return []
    
    async def get_agent_card(self, agent_id: str) -> Optional[AgentCard]:
        """Get agent card by ID."""
        return self.agents.get(agent_id)
    
    async def update_status(self, agent_id: str, status: AgentStatus) -> bool:
        """Update agent status."""
        try:
            if agent_id in self.agents:
                self.agents[agent_id].status = status
                self.agents[agent_id].updated_at = datetime.utcnow()
                
                # Update health status
                if agent_id in self.health_status:
                    self.health_status[agent_id].status = status
                    self.health_status[agent_id].last_check = datetime.utcnow()
                
                self.logger.info("Agent status updated", 
                               agent_id=agent_id,
                               status=status)
                return True
            else:
                self.logger.warning("Agent not found for status update", agent_id=agent_id)
                return False
                
        except Exception as e:
            self.logger.error("Status update failed", agent_id=agent_id, error=str(e))
            return False
    
    async def rank_agents(self, capability: str) -> List[RankedAgent]:
        """Rank agents by capability performance."""
        try:
            capable_agents = []
            
            for agent_id, agent in self.agents.items():
                if capability in self.agent_capabilities.get(agent_id, set()):
                    # Calculate score based on performance and availability
                    performance_score = self.agent_performance.get(agent_id, {}).get("success_rate", 0.0)
                    availability_score = 1.0 if agent.status == AgentStatus.READY else 0.0
                    load_score = 1.0 - self.agent_load.get(agent_id, 0.0)
                    
                    total_score = (performance_score * 0.5 + 
                                 availability_score * 0.3 + 
                                 load_score * 0.2)
                    
                    capable_agents.append((agent, total_score))
            
            # Sort by score and rank
            capable_agents.sort(key=lambda x: x[1], reverse=True)
            
            ranked_agents = []
            for rank, (agent, score) in enumerate(capable_agents, 1):
                ranked_agents.append(RankedAgent(
                    agent=agent,
                    rank=rank,
                    score=score,
                    match_details={
                        "performance_score": self.agent_performance.get(agent.id, {}).get("success_rate", 0.0),
                        "availability": agent.status.value,
                        "current_load": self.agent_load.get(agent.id, 0.0)
                    }
                ))
            
            return ranked_agents
            
        except Exception as e:
            self.logger.error("Agent ranking failed", capability=capability, error=str(e))
            return []
    
    async def negotiate_capability(
        self, 
        requirement: str, 
        candidates: List[str]
    ) -> Optional[str]:
        """
        Negotiate capability requirements between agents.
        
        Args:
            requirement: Required capability
            candidates: List of candidate agent IDs
            
        Returns:
            Selected agent ID or None if negotiation fails
        """
        try:
            self.logger.info("Starting capability negotiation", 
                           requirement=requirement,
                           candidates=candidates)
            
            # Filter candidates by capability
            capable_candidates = [
                agent_id for agent_id in candidates
                if requirement in self.agent_capabilities.get(agent_id, set())
            ]
            
            if not capable_candidates:
                self.logger.warning("No candidates have required capability", requirement=requirement)
                return None
            
            # Score candidates
            scored_candidates = []
            for agent_id in capable_candidates:
                score = self._calculate_negotiation_score(agent_id, requirement)
                scored_candidates.append((agent_id, score))
            
            # Select best candidate
            scored_candidates.sort(key=lambda x: x[1], reverse=True)
            selected_agent = scored_candidates[0][0]
            
            self.logger.info("Capability negotiation complete", 
                           requirement=requirement,
                           selected_agent=selected_agent,
                           score=scored_candidates[0][1])
            
            return selected_agent
            
        except Exception as e:
            self.logger.error("Capability negotiation failed", 
                            requirement=requirement,
                            error=str(e))
            return None
    
    async def get_team_recommendations(self, task_requirements: List[str]) -> List[TeamComposition]:
        """Get team composition recommendations for a task."""
        try:
            self.logger.info("Generating team recommendations", requirements=task_requirements)
            
            # Find agents for each requirement
            requirement_agents: Dict[str, List[AgentCard]] = {}
            for requirement in task_requirements:
                matches = await self.discover(CapabilityQuery(
                    required_capabilities=[requirement],
                    discovery_method=DiscoveryMethod.PERFORMANCE_WEIGHTED
                ))
                requirement_agents[requirement] = [match.agent for match in matches[:3]]  # Top 3
            
            # Generate team combinations
            team_compositions = []
            
            # Simple team generation - could be more sophisticated
            for requirement, agents in requirement_agents.items():
                if agents:
                    # Create team with one agent per requirement
                    team_agents = [agents[0]]  # Take first agent for each requirement
                    team_capabilities = set()
                    for agent in team_agents:
                        team_capabilities.update(cap.name for cap in agent.capabilities)
                    
                    # Calculate team metrics
                    total_cost = sum(
                        agent.resource_requirements.get("hourly_cost", 0) 
                        for agent in team_agents
                    )
                    estimated_time = timedelta(hours=1)  # Simplified
                    load_balance = self._calculate_team_load_balance(team_agents)
                    confidence = self._calculate_team_confidence(team_agents, task_requirements)
                    
                    team_composition = TeamComposition(
                        team_id=str(uuid.uuid4()),
                        agents=team_agents,
                        total_capabilities=team_capabilities,
                        estimated_cost=total_cost,
                        estimated_completion_time=estimated_time,
                        load_balance_score=load_balance,
                        confidence_score=confidence
                    )
                    
                    team_compositions.append(team_composition)
            
            # Sort by confidence score
            team_compositions.sort(key=lambda x: x.confidence_score, reverse=True)
            
            self.logger.info("Team recommendations generated", 
                           count=len(team_compositions))
            
            return team_compositions
            
        except Exception as e:
            self.logger.error("Team recommendation generation failed", error=str(e))
            return []
    
    async def get_available_agents(self) -> List[AgentCard]:
        """Get all available agents."""
        return [
            agent for agent in self.agents.values()
            if agent.status == AgentStatus.READY
        ]
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health status."""
        try:
            total_agents = len(self.agents)
            healthy_agents = sum(
                1 for agent in self.agents.values()
                if agent.status in [AgentStatus.READY, AgentStatus.BUSY]
            )
            unhealthy_agents = total_agents - healthy_agents
            
            # Calculate health percentage
            health_percentage = (healthy_agents / total_agents * 100) if total_agents > 0 else 0
            
            # Determine overall status
            if health_percentage >= 90:
                self.status = RegistryStatus.HEALTHY
            elif health_percentage >= 70:
                self.status = RegistryStatus.DEGRADED
            else:
                self.status = RegistryStatus.UNHEALTHY
            
            return {
                "status": self.status.value,
                "total_agents": total_agents,
                "healthy_agents": healthy_agents,
                "unhealthy_agents": unhealthy_agents,
                "health_percentage": health_percentage,
                "last_updated": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error("System health check failed", error=str(e))
            return {
                "status": RegistryStatus.UNHEALTHY.value,
                "error": str(e)
            }
    
    # Protected methods
    
    def _validate_agent_card(self, agent_card: AgentCard) -> Dict[str, Any]:
        """Validate agent card for registration."""
        errors = []
        
        # Check required fields
        if not agent_card.id:
            errors.append("Agent ID is required")
        if not agent_card.name:
            errors.append("Agent name is required")
        if not agent_card.capabilities:
            errors.append("At least one capability is required")
        
        # Check capability validity
        for capability in agent_card.capabilities:
            if not capability.name:
                errors.append("Capability name is required")
            if capability.confidence < 0.0 or capability.confidence > 1.0:
                errors.append(f"Capability confidence must be between 0 and 1: {capability.name}")
        
        return {
            "valid": len(errors) == 0,
            "error": "; ".join(errors) if errors else None
        }
    
    async def _add_new_agent(self, agent_card: AgentCard) -> None:
        """Add new agent to registry."""
        agent_id = agent_card.id
        
        # Store agent card
        self.agents[agent_id] = agent_card
        
        # Index capabilities
        self.agent_capabilities[agent_id] = {
            cap.name for cap in agent_card.capabilities
        }
        
        # Index domains
        self.agent_domains[agent_id] = []
        for capability in agent_card.capabilities:
            if hasattr(capability, 'domain') and capability.domain:
                self.agent_domains[agent_id].append(capability.domain)
    
    async def _update_agent_registration(self, agent_card: AgentCard) -> None:
        """Update existing agent registration."""
        agent_id = agent_card.id
        
        # Update agent card
        self.agents[agent_id] = agent_card
        
        # Update capability index
        self.agent_capabilities[agent_id] = {
            cap.name for cap in agent_card.capabilities
        }
        
        # Update domain index
        self.agent_domains[agent_id] = []
        for capability in agent_card.capabilities:
            if hasattr(capability, 'domain') and capability.domain:
                self.agent_domains[agent_id].append(capability.domain)
    
    def _filter_candidates(self, query: CapabilityQuery) -> List[AgentCard]:
        """Filter agents by basic requirements."""
        candidates = []
        
        for agent_id, agent in self.agents.items():
            # Skip excluded agents
            if agent_id in query.exclude_agents:
                continue
            
            # Check if agent has required capabilities
            agent_capabilities = self.agent_capabilities.get(agent_id, set())
            if all(cap in agent_capabilities for cap in query.required_capabilities):
                # Check confidence requirements
                if self._check_capability_confidence(agent, query.required_capabilities, query.min_confidence):
                    # Check cost constraints
                    if query.max_cost is None or self._check_cost_constraints(agent, query.max_cost):
                        candidates.append(agent)
        
        return candidates
    
    def _check_capability_confidence(
        self, 
        agent: AgentCard, 
        required_capabilities: List[str], 
        min_confidence: float
    ) -> bool:
        """Check if agent meets confidence requirements."""
        for capability in agent.capabilities:
            if capability.name in required_capabilities:
                if capability.confidence < min_confidence:
                    return False
        return True
    
    def _check_cost_constraints(self, agent: AgentCard, max_cost: float) -> bool:
        """Check if agent meets cost constraints."""
        hourly_cost = agent.resource_requirements.get("hourly_cost", 0)
        return hourly_cost <= max_cost
    
    async def _capability_based_discovery(
        self, 
        candidates: List[AgentCard], 
        query: CapabilityQuery
    ) -> List[AgentMatch]:
        """Discover agents using capability-based matching."""
        matches = []
        
        for agent in candidates:
            # Calculate capability overlap
            agent_capabilities = {cap.name for cap in agent.capabilities}
            overlap = [cap for cap in query.required_capabilities if cap in agent_capabilities]
            
            # Calculate match score
            match_score = len(overlap) / len(query.required_capabilities)
            
            # Apply confidence penalty
            confidence_penalty = 0.0
            for capability in agent.capabilities:
                if capability.name in query.required_capabilities:
                    if capability.confidence < 1.0:
                        confidence_penalty += (1.0 - capability.confidence) * 0.1
            
            match_score -= confidence_penalty
            
            # Calculate other metrics
            cost_estimate = agent.resource_requirements.get("hourly_cost", 0)
            response_time = self.agent_performance.get(agent.id, {}).get("avg_response_time", 0.0)
            availability = 1.0 if agent.status == AgentStatus.READY else 0.5
            
            matches.append(AgentMatch(
                agent=agent,
                match_score=max(0.0, match_score),
                capability_overlap=overlap,
                cost_estimate=cost_estimate,
                estimated_response_time=response_time,
                availability_score=availability
            ))
        
        return matches
    
    async def _semantic_discovery(
        self, 
        candidates: List[AgentCard], 
        query: CapabilityQuery
    ) -> List[AgentMatch]:
        """Discover agents using semantic similarity."""
        # Simplified semantic discovery - would use embeddings in production
        return await self._capability_based_discovery(candidates, query)
    
    async def _performance_weighted_discovery(
        self, 
        candidates: List[AgentCard], 
        query: CapabilityQuery
    ) -> List[AgentMatch]:
        """Discover agents with performance weighting."""
        matches = await self._capability_based_discovery(candidates, query)
        
        # Apply performance weighting
        for match in matches:
            performance_data = self.agent_performance.get(match.agent.id, {})
            success_rate = performance_data.get("success_rate", 0.5)
            
            # Boost score based on performance
            performance_boost = (success_rate - 0.5) * 0.3
            match.match_score = min(1.0, match.match_score + performance_boost)
        
        return matches
    
    async def _cost_optimized_discovery(
        self, 
        candidates: List[AgentCard], 
        query: CapabilityQuery
    ) -> List[AgentMatch]:
        """Discover agents with cost optimization."""
        matches = await self._capability_based_discovery(candidates, query)
        
        # Apply cost optimization
        if matches:
            min_cost = min(match.cost_estimate for match in matches)
            max_cost = max(match.cost_estimate for match in matches)
            
            for match in matches:
                if max_cost > min_cost:
                    cost_factor = 1.0 - ((match.cost_estimate - min_cost) / (max_cost - min_cost)) * 0.2
                    match.match_score *= cost_factor
        
        return matches
    
    async def _affinity_based_discovery(
        self, 
        candidates: List[AgentCard], 
        query: CapabilityQuery
    ) -> List[AgentMatch]:
        """Discover agents using affinity-based routing."""
        # Simplified affinity discovery - would use historical collaboration data
        return await self._capability_based_discovery(candidates, query)
    
    def _calculate_negotiation_score(self, agent_id: str, requirement: str) -> float:
        """Calculate negotiation score for an agent."""
        score = 0.0
        
        # Performance score
        performance_data = self.agent_performance.get(agent_id, {})
        success_rate = performance_data.get("success_rate", 0.5)
        score += success_rate * 0.4
        
        # Availability score
        agent = self.agents.get(agent_id)
        if agent and agent.status == AgentStatus.READY:
            score += 0.3
        
        # Load score (lower load = higher score)
        current_load = self.agent_load.get(agent_id, 0.0)
        load_score = 1.0 - current_load
        score += load_score * 0.3
        
        return score
    
    def _calculate_team_load_balance(self, agents: List[AgentCard]) -> float:
        """Calculate load balance score for a team."""
        if not agents:
            return 0.0
        
        loads = [self.agent_load.get(agent.id, 0.0) for agent in agents]
        avg_load = sum(loads) / len(loads)
        variance = sum((load - avg_load) ** 2 for load in loads) / len(loads)
        
        # Lower variance = better load balance
        return max(0.0, 1.0 - variance)
    
    def _calculate_team_confidence(
        self, 
        agents: List[AgentCard], 
        requirements: List[str]
    ) -> float:
        """Calculate confidence score for a team."""
        if not agents or not requirements:
            return 0.0
        
        total_confidence = 0.0
        covered_requirements = set()
        
        for agent in agents:
            for capability in agent.capabilities:
                if capability.name in requirements:
                    total_confidence += capability.confidence
                    covered_requirements.add(capability.name)
        
        # Penalize uncovered requirements
        coverage_penalty = (len(requirements) - len(covered_requirements)) * 0.2
        
        return max(0.0, (total_confidence / len(requirements)) - coverage_penalty)
    
    def _generate_cache_key(self, query: CapabilityQuery) -> str:
        """Generate cache key for discovery query."""
        # Create deterministic cache key
        key_parts = [
            ",".join(sorted(query.required_capabilities)),
            str(query.min_confidence),
            str(query.max_cost) if query.max_cost else "none",
            ",".join(sorted(query.preferred_domains)),
            ",".join(sorted(query.exclude_agents)),
            query.discovery_method.value
        ]
        return "|".join(key_parts)
    
    def _start_background_tasks(self) -> None:
        """Start background maintenance tasks."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        self._health_monitoring_task = asyncio.create_task(self._health_monitoring_loop())
    
    async def _cleanup_loop(self) -> None:
        """Background cleanup loop."""
        while True:
            try:
                await asyncio.sleep(300)  # Every 5 minutes
                await self._cleanup_expired_data()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("Cleanup loop error", error=str(e))
    
    async def _health_monitoring_loop(self) -> None:
        """Background health monitoring loop."""
        while True:
            try:
                await asyncio.sleep(60)  # Every minute
                await self._update_health_status()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("Health monitoring error", error=str(e))
    
    async def _cleanup_expired_data(self) -> None:
        """Clean up expired data and cache entries."""
        try:
            # Clean up expired discovery cache
            current_time = datetime.utcnow()
            expired_keys = [
                key for key, (_, cache_time) in self.discovery_cache.items()
                if current_time - cache_time > self.cache_ttl
            ]
            
            for key in expired_keys:
                del self.discovery_cache[key]
            
            if expired_keys:
                self.logger.debug("Cleaned up expired cache entries", count=len(expired_keys))
            
            self.last_cleanup = current_time
            
        except Exception as e:
            self.logger.error("Data cleanup failed", error=str(e))
    
    async def _update_health_status(self) -> None:
        """Update health status for all agents."""
        try:
            # This would implement actual health checks
            # For now, just update timestamps
            current_time = datetime.utcnow()
            
            for agent_id in self.health_status:
                self.health_status[agent_id].last_check = current_time
            
        except Exception as e:
            self.logger.error("Health status update failed", error=str(e))
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the registry."""
        self.logger.info("Shutting down agent registry")
        
        # Cancel background tasks
        if self._cleanup_task:
            self._cleanup_task.cancel()
        if self._health_monitoring_task:
            self._health_monitoring_task.cancel()
        
        # Wait for tasks to complete
        if self._cleanup_task:
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        if self._health_monitoring_task:
            try:
                await self._health_monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Agent registry shutdown complete")
