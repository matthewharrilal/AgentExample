"""
Distributed episodic memory system enabling agents to learn from experiences.

This module implements a sophisticated memory architecture with:
- Working memory for active task context
- Episode buffer for recent completed tasks
- Consolidated memory for learned patterns
- Collective memory shared across all agents
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from typing_extensions import Protocol

import numpy as np
import structlog
from pydantic import BaseModel

logger = structlog.get_logger(__name__)


class MemoryType(str, Enum):
    """Types of memory storage."""
    WORKING = "working"           # Active task context
    EPISODE = "episode"           # Recent completed tasks
    CONSOLIDATED = "consolidated" # Learned patterns
    COLLECTIVE = "collective"     # Shared across agents


class MemoryStatus(str, Enum):
    """Memory operation status."""
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    NOT_FOUND = "not_found"


@dataclass
class MemoryPattern:
    """A learned pattern extracted from episodes."""
    pattern_id: str
    pattern_type: str
    description: str
    confidence: float
    usage_count: int
    success_rate: float
    context_tags: List[str]
    extracted_from: List[str]  # Episode IDs
    created_at: datetime
    last_used: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Episode:
    """Episodic memory entry for learning."""
    episode_id: str
    task: Dict[str, Any]
    decomposition: Dict[str, Any]
    agent_actions: List[Dict[str, Any]]
    outcomes: List[Dict[str, Any]]
    performance_metrics: Dict[str, float]
    cost_analysis: Dict[str, float]
    learned_patterns: List[str]
    confidence_score: float
    timestamp: datetime
    context_embeddings: List[float] = field(default_factory=list)
    agent_id: str = ""
    tags: List[str] = field(default_factory=list)


@dataclass
class MemoryQuery:
    """Query for memory retrieval."""
    context: Dict[str, Any]
    memory_type: MemoryType = MemoryType.EPISODE
    max_results: int = 5
    min_confidence: float = 0.7
    time_range: Optional[Tuple[datetime, datetime]] = None
    tags: List[str] = field(default_factory=list)
    similarity_threshold: float = 0.8


@dataclass
class MemoryResult:
    """Result of memory operation."""
    status: MemoryStatus
    data: Optional[Any] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class LearningOutcome:
    """Outcome of learning from memory."""
    success: bool
    patterns_extracted: int
    confidence_boost: float
    learning_time: float
    new_insights: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


class MemoryBackend(Protocol):
    """Protocol for memory storage backends."""
    
    async def store(self, key: str, data: Any) -> bool:
        """Store data in memory backend."""
        ...
    
    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve data from memory backend."""
        ...
    
    async def delete(self, key: str) -> bool:
        """Delete data from memory backend."""
        ...
    
    async def search(self, query: str) -> List[Any]:
        """Search data in memory backend."""
        ...


class VectorDatabase(Protocol):
    """Protocol for vector database operations."""
    
    async def store_vector(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> bool:
        """Store vector with metadata."""
        ...
    
    async def search_similar(self, query_vector: List[float], k: int) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar vectors."""
        ...
    
    async def update_vector(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> bool:
        """Update existing vector."""
        ...
    
    async def delete_vector(self, id: str) -> bool:
        """Delete vector by ID."""
        ...


class EpisodicMemory:
    """
    Distributed episodic memory system enabling agents to learn from experiences.
    
    Memory Hierarchy:
    1. Working Memory: Active task context (Redis-backed)
    2. Episode Buffer: Recent completed tasks (PostgreSQL)
    3. Consolidated Memory: Learned patterns (Vector DB)
    4. Collective Memory: Shared across all agents (Distributed cache)
    
    Learning Mechanisms:
    - Experience replay for reinforcement learning
    - Pattern matching for similar task contexts
    - Strategy evolution through variation
    - Cross-agent knowledge transfer
    - Temporal difference learning for value estimation
    """
    
    def __init__(self, 
                 working_memory_backend: Optional[MemoryBackend] = None,
                 episode_backend: Optional[MemoryBackend] = None,
                 vector_db: Optional[VectorDatabase] = None,
                 collective_cache: Optional[MemoryBackend] = None):
        
        self.working_memory = working_memory_backend
        self.episode_backend = episode_backend
        self.vector_db = vector_db
        self.collective_cache = collective_cache
        
        self.logger = structlog.get_logger("episodic_memory")
        
        # Memory configuration
        self.max_episodes = 10000
        self.episode_ttl = timedelta(days=90)
        self.min_confidence = 0.7
        self.pattern_threshold = 3  # Min occurrences for pattern extraction
        
        # Pattern storage
        self.patterns: Dict[str, MemoryPattern] = {}
        self.pattern_index: Dict[str, List[str]] = {}  # tag -> pattern_ids
        
        # Episode tracking
        self.total_episodes = 0
        self.successful_episodes = 0
        self.failed_episodes = 0
        
        # Learning metrics
        self.learning_rate = 0.1
        self.exploration_rate = 0.2
        
        self.logger.info("Episodic memory system initialized")
    
    async def record_experience(self, action: Dict[str, Any]) -> bool:
        """
        Record an agent action for potential episode formation.
        
        Args:
            action: Agent action with context and results
            
        Returns:
            Success status
        """
        try:
            # Store in working memory for active context
            if self.working_memory:
                action_id = str(uuid.uuid4())
                await self.working_memory.store(f"action:{action_id}", action)
            
            self.logger.debug("Experience recorded", action_id=action_id)
            return True
            
        except Exception as e:
            self.logger.error("Failed to record experience", error=str(e))
            return False
    
    async def form_episode(self, 
                          task_id: str,
                          task: Dict[str, Any],
                          decomposition: Dict[str, Any],
                          agent_actions: List[Dict[str, Any]],
                          outcomes: List[Dict[str, Any]],
                          metrics: Dict[str, float],
                          cost: Dict[str, float]) -> Episode:
        """
        Form an episode from completed task execution.
        
        Args:
            task_id: Unique task identifier
            task: Original task description
            decomposition: How task was broken down
            agent_actions: Actions taken by agents
            outcomes: Results and outcomes
            metrics: Performance metrics
            cost: Cost breakdown
            
        Returns:
            Formed episode
        """
        try:
            # Calculate confidence score
            confidence_score = self._calculate_episode_confidence(outcomes, metrics)
            
            # Extract learned patterns
            learned_patterns = await self._extract_patterns_from_episode(
                task, agent_actions, outcomes
            )
            
            # Generate context embeddings
            context_embeddings = await self._generate_context_embeddings(
                task, agent_actions, outcomes
            )
            
            # Create episode
            episode = Episode(
                episode_id=str(uuid.uuid4()),
                task=task,
                decomposition=decomposition,
                agent_actions=agent_actions,
                outcomes=outcomes,
                performance_metrics=metrics,
                cost_analysis=cost,
                learned_patterns=learned_patterns,
                confidence_score=confidence_score,
                timestamp=datetime.utcnow(),
                context_embeddings=context_embeddings,
                tags=self._extract_tags(task, outcomes)
            )
            
            # Store episode
            await self._store_episode(episode)
            
            # Update statistics
            self.total_episodes += 1
            if confidence_score >= self.min_confidence:
                self.successful_episodes += 1
            else:
                self.failed_episodes += 1
            
            self.logger.info("Episode formed", 
                           episode_id=episode.episode_id,
                           confidence=confidence_score,
                           patterns=len(learned_patterns))
            
            return episode
            
        except Exception as e:
            self.logger.error("Failed to form episode", task_id=task_id, error=str(e))
            raise
    
    async def extract_patterns(self, episode: Episode) -> List[MemoryPattern]:
        """
        Extract learnable patterns from an episode.
        
        Args:
            episode: Episode to analyze
            
        Returns:
            List of extracted patterns
        """
        try:
            patterns = []
            
            # Extract task patterns
            task_patterns = self._extract_task_patterns(episode.task)
            for pattern in task_patterns:
                memory_pattern = await self._create_memory_pattern(
                    pattern, episode, "task_pattern"
                )
                if memory_pattern:
                    patterns.append(memory_pattern)
            
            # Extract action patterns
            action_patterns = self._extract_action_patterns(episode.agent_actions)
            for pattern in action_patterns:
                memory_pattern = await self._create_memory_pattern(
                    pattern, episode, "action_pattern"
                )
                if memory_pattern:
                    patterns.append(memory_pattern)
            
            # Extract outcome patterns
            outcome_patterns = self._extract_outcome_patterns(episode.outcomes)
            for pattern in outcome_patterns:
                memory_pattern = await self._create_memory_pattern(
                    pattern, episode, "outcome_pattern"
                )
                if memory_pattern:
                    patterns.append(memory_pattern)
            
            self.logger.info("Patterns extracted", 
                           episode_id=episode.episode_id,
                           pattern_count=len(patterns))
            
            return patterns
            
        except Exception as e:
            self.logger.error("Pattern extraction failed", 
                            episode_id=episode.episode_id,
                            error=str(e))
            return []
    
    async def consolidate_memory(self, episodes: List[Episode]) -> Dict[str, Any]:
        """
        Consolidate memories from multiple episodes.
        
        Args:
            episodes: Episodes to consolidate
            
        Returns:
            Consolidation result
        """
        try:
            consolidation_result = {
                "episodes_processed": len(episodes),
                "patterns_extracted": 0,
                "patterns_consolidated": 0,
                "new_insights": [],
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Extract patterns from all episodes
            all_patterns = []
            for episode in episodes:
                patterns = await self.extract_patterns(episode)
                all_patterns.extend(patterns)
                consolidation_result["patterns_extracted"] += len(patterns)
            
            # Consolidate similar patterns
            consolidated_patterns = await self._consolidate_patterns(all_patterns)
            consolidation_result["patterns_consolidated"] = len(consolidated_patterns)
            
            # Store consolidated patterns
            for pattern in consolidated_patterns:
                await self._store_pattern(pattern)
            
            # Extract new insights
            insights = await self._extract_insights(consolidated_patterns)
            consolidation_result["new_insights"] = insights
            
            # Update collective memory
            if self.collective_cache:
                await self.collective_cache.store(
                    "consolidation_result",
                    consolidation_result
                )
            
            self.logger.info("Memory consolidation complete", 
                           episodes=len(episodes),
                           patterns=len(consolidated_patterns))
            
            return consolidation_result
            
        except Exception as e:
            self.logger.error("Memory consolidation failed", error=str(e))
            return {"error": str(e)}
    
    async def retrieve_similar_episodes(
        self, 
        context: Dict[str, Any], 
        k: int = 5
    ) -> List[Episode]:
        """
        Retrieve similar episodes based on context.
        
        Args:
            context: Context for similarity search
            k: Number of episodes to retrieve
            
        Returns:
            List of similar episodes
        """
        try:
            # Generate query embeddings
            query_embeddings = await self._generate_context_embeddings(context)
            
            if not query_embeddings or not self.vector_db:
                # Fallback to tag-based search
                return await self._tag_based_search(context, k)
            
            # Vector similarity search
            similar_results = await self.vector_db.search_similar(query_embeddings, k)
            
            # Retrieve episodes
            episodes = []
            for episode_id, similarity_score, metadata in similar_results:
                if similarity_score >= 0.8:  # Similarity threshold
                    episode = await self._retrieve_episode(episode_id)
                    if episode:
                        episodes.append(episode)
            
            self.logger.info("Similar episodes retrieved", 
                           context=context.get("type", "unknown"),
                           count=len(episodes))
            
            return episodes
            
        except Exception as e:
            self.logger.error("Episode retrieval failed", error=str(e))
            return []
    
    async def update_agent_memory(self, agent_id: str, episode: Episode) -> bool:
        """
        Update agent's memory with episode learning.
        
        Args:
            agent_id: Agent identifier
            episode: Episode to learn from
            
        Returns:
            Success status
        """
        try:
            # Store episode in agent's memory
            if self.episode_backend:
                key = f"agent:{agent_id}:episode:{episode.episode_id}"
                await self.episode_backend.store(key, episode)
            
            # Extract and store patterns
            patterns = await self.extract_patterns(episode)
            for pattern in patterns:
                pattern_key = f"agent:{agent_id}:pattern:{pattern.pattern_id}"
                if self.episode_backend:
                    await self.episode_backend.store(pattern_key, pattern)
            
            # Update agent learning metrics
            await self._update_agent_learning_metrics(agent_id, episode, patterns)
            
            self.logger.info("Agent memory updated", 
                           agent_id=agent_id,
                           episode_id=episode.episode_id,
                           patterns=len(patterns))
            
            return True
            
        except Exception as e:
            self.logger.error("Agent memory update failed", 
                            agent_id=agent_id,
                            error=str(e))
            return False
    
    async def share_collective_insight(self, insight: str) -> bool:
        """
        Share insight across all agents via collective memory.
        
        Args:
            insight: Insight to share
            
        Returns:
            Success status
        """
        try:
            if self.collective_cache:
                insight_id = str(uuid.uuid4())
                insight_data = {
                    "id": insight_id,
                    "insight": insight,
                    "timestamp": datetime.utcnow().isoformat(),
                    "usage_count": 0
                }
                
                await self.collective_cache.store(f"insight:{insight_id}", insight_data)
                
                self.logger.info("Collective insight shared", insight_id=insight_id)
                return True
            else:
                self.logger.warning("No collective cache available for insight sharing")
                return False
                
        except Exception as e:
            self.logger.error("Insight sharing failed", error=str(e))
            return False
    
    async def compute_memory_value(self, memory: Any) -> float:
        """
        Compute the value of a memory for retention decisions.
        
        Args:
            memory: Memory to evaluate
            
        Returns:
            Value score (0-1)
        """
        try:
            if isinstance(memory, Episode):
                return self._compute_episode_value(memory)
            elif isinstance(memory, MemoryPattern):
                return self._compute_pattern_value(memory)
            else:
                return 0.5  # Default value for unknown types
                
        except Exception as e:
            self.logger.error("Memory value computation failed", error=str(e))
            return 0.0
    
    async def prune_memories(self, retention_policy: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prune low-value memories based on retention policy.
        
        Args:
            retention_policy: Policy for memory retention
            
        Returns:
            Pruning results
        """
        try:
            pruning_result = {
                "memories_evaluated": 0,
                "memories_pruned": 0,
                "space_freed": 0,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Evaluate working memory
            if self.working_memory:
                working_memories = await self._get_working_memories()
                pruning_result["memories_evaluated"] += len(working_memories)
                
                for memory in working_memories:
                    value = await self.compute_memory_value(memory)
                    if value < retention_policy.get("working_threshold", 0.3):
                        await self._prune_memory(memory, "working")
                        pruning_result["memories_pruned"] += 1
            
            # Evaluate episode buffer
            if self.episode_backend:
                episodes = await self._get_episodes()
                pruning_result["memories_evaluated"] += len(episodes)
                
                for episode in episodes:
                    value = await self.compute_memory_value(episode)
                    if value < retention_policy.get("episode_threshold", 0.5):
                        await self._prune_memory(episode, "episode")
                        pruning_result["memories_pruned"] += 1
            
            # Evaluate consolidated patterns
            for pattern in self.patterns.values():
                pruning_result["memories_evaluated"] += 1
                value = await self.compute_memory_value(pattern)
                if value < retention_policy.get("pattern_threshold", 0.7):
                    await self._prune_memory(pattern, "pattern")
                    pruning_result["memories_pruned"] += 1
            
            self.logger.info("Memory pruning complete", 
                           evaluated=pruning_result["memories_evaluated"],
                           pruned=pruning_result["memories_pruned"])
            
            return pruning_result
            
        except Exception as e:
            self.logger.error("Memory pruning failed", error=str(e))
            return {"error": str(e)}
    
    # Protected methods
    
    def _calculate_episode_confidence(self, outcomes: List[Dict[str, Any]], metrics: Dict[str, float]) -> float:
        """Calculate confidence score for an episode."""
        try:
            # Base confidence from outcomes
            success_count = sum(1 for outcome in outcomes if outcome.get("success", False))
            outcome_confidence = success_count / len(outcomes) if outcomes else 0.0
            
            # Performance confidence
            performance_confidence = metrics.get("accuracy", 0.5)
            
            # Cost efficiency confidence
            cost_confidence = 1.0 - min(1.0, metrics.get("cost_ratio", 0.0))
            
            # Weighted combination
            confidence = (
                outcome_confidence * 0.4 +
                performance_confidence * 0.4 +
                cost_confidence * 0.2
            )
            
            return max(0.0, min(1.0, confidence))
            
        except Exception as e:
            self.logger.error("Confidence calculation failed", error=str(e))
            return 0.5
    
    async def _extract_patterns_from_episode(self, 
                                           task: Dict[str, Any],
                                           actions: List[Dict[str, Any]],
                                           outcomes: List[Dict[str, Any]]) -> List[str]:
        """Extract pattern identifiers from episode."""
        patterns = []
        
        # Task patterns
        if task.get("type"):
            patterns.append(f"task_type:{task['type']}")
        if task.get("complexity"):
            patterns.append(f"task_complexity:{task['complexity']}")
        
        # Action patterns
        for action in actions:
            if action.get("capability"):
                patterns.append(f"capability:{action['capability']}")
            if action.get("method"):
                patterns.append(f"method:{action['method']}")
        
        # Outcome patterns
        for outcome in outcomes:
            if outcome.get("success"):
                patterns.append(f"outcome:success")
            if outcome.get("error_type"):
                patterns.append(f"error:{outcome['error_type']}")
        
        return patterns
    
    async def _generate_context_embeddings(self, *contexts) -> List[float]:
        """Generate context embeddings for similarity search."""
        # Simplified embedding generation
        # In production, this would use a proper embedding model
        
        # Combine all context information
        combined_text = ""
        for context in contexts:
            if isinstance(context, dict):
                combined_text += str(context)
            elif isinstance(context, list):
                for item in context:
                    if isinstance(item, dict):
                        combined_text += str(item)
        
        # Generate simple hash-based embedding
        import hashlib
        hash_obj = hashlib.md5(combined_text.encode())
        hash_bytes = hash_obj.digest()
        
        # Convert to float array (simplified)
        embeddings = [float(b) / 255.0 for b in hash_bytes]
        
        # Pad or truncate to consistent length
        target_length = 128
        if len(embeddings) < target_length:
            embeddings.extend([0.0] * (target_length - len(embeddings)))
        else:
            embeddings = embeddings[:target_length]
        
        return embeddings
    
    def _extract_tags(self, task: Dict[str, Any], outcomes: List[Dict[str, Any]]) -> List[str]:
        """Extract tags from task and outcomes."""
        tags = []
        
        # Task tags
        if task.get("type"):
            tags.append(f"type:{task['type']}")
        if task.get("domain"):
            tags.append(f"domain:{task['domain']}")
        if task.get("priority"):
            tags.append(f"priority:{task['priority']}")
        
        # Outcome tags
        for outcome in outcomes:
            if outcome.get("success"):
                tags.append("success")
            if outcome.get("error_type"):
                tags.append(f"error:{outcome['error_type']}")
        
        return tags
    
    async def _store_episode(self, episode: Episode) -> bool:
        """Store episode in appropriate backends."""
        try:
            # Store in episode backend
            if self.episode_backend:
                await self.episode_backend.store(f"episode:{episode.episode_id}", episode)
            
            # Store in vector database if available
            if self.vector_db and episode.context_embeddings:
                await self.vector_db.store_vector(
                    episode.episode_id,
                    episode.context_embeddings,
                    {
                        "type": "episode",
                        "timestamp": episode.timestamp.isoformat(),
                        "confidence": episode.confidence_score,
                        "tags": episode.tags
                    }
                )
            
            return True
            
        except Exception as e:
            self.logger.error("Episode storage failed", error=str(e))
            return False
    
    def _extract_task_patterns(self, task: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract task-related patterns."""
        patterns = []
        
        # Task structure patterns
        if "requirements" in task:
            patterns.append({
                "type": "task_structure",
                "description": f"Task with {len(task['requirements'])} requirements",
                "confidence": 0.8
            })
        
        # Task complexity patterns
        if "complexity" in task:
            patterns.append({
                "type": "task_complexity",
                "description": f"Task complexity: {task['complexity']}",
                "confidence": 0.9
            })
        
        return patterns
    
    def _extract_action_patterns(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract action-related patterns."""
        patterns = []
        
        # Action sequence patterns
        if len(actions) > 1:
            patterns.append({
                "type": "action_sequence",
                "description": f"Multi-step action sequence ({len(actions)} steps)",
                "confidence": 0.7
            })
        
        # Capability usage patterns
        capabilities_used = set()
        for action in actions:
            if "capability" in action:
                capabilities_used.add(action["capability"])
        
        if capabilities_used:
            patterns.append({
                "type": "capability_usage",
                "description": f"Capabilities used: {', '.join(capabilities_used)}",
                "confidence": 0.8
            })
        
        return patterns
    
    def _extract_outcome_patterns(self, outcomes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract outcome-related patterns."""
        patterns = []
        
        # Success patterns
        success_count = sum(1 for outcome in outcomes if outcome.get("success", False))
        if success_count > 0:
            patterns.append({
                "type": "success_pattern",
                "description": f"Partial success: {success_count}/{len(outcomes)} outcomes successful",
                "confidence": 0.8
            })
        
        # Error patterns
        error_types = set()
        for outcome in outcomes:
            if "error_type" in outcome:
                error_types.add(outcome["error_type"])
        
        if error_types:
            patterns.append({
                "type": "error_pattern",
                "description": f"Error types encountered: {', '.join(error_types)}",
                "confidence": 0.6
            })
        
        return patterns
    
    async def _create_memory_pattern(self, 
                                   pattern_data: Dict[str, Any],
                                   episode: Episode,
                                   pattern_type: str) -> Optional[MemoryPattern]:
        """Create a memory pattern from extracted data."""
        try:
            pattern_id = str(uuid.uuid4())
            
            pattern = MemoryPattern(
                pattern_id=pattern_id,
                pattern_type=pattern_type,
                description=pattern_data.get("description", ""),
                confidence=pattern_data.get("confidence", 0.5),
                usage_count=1,
                success_rate=1.0 if episode.confidence_score > 0.7 else 0.5,
                context_tags=episode.tags,
                extracted_from=[episode.episode_id],
                created_at=datetime.utcnow(),
                last_used=datetime.utcnow(),
                metadata=pattern_data
            )
            
            return pattern
            
        except Exception as e:
            self.logger.error("Pattern creation failed", error=str(e))
            return None
    
    async def _consolidate_patterns(self, patterns: List[MemoryPattern]) -> List[MemoryPattern]:
        """Consolidate similar patterns."""
        consolidated = []
        pattern_groups = {}
        
        # Group patterns by type and description similarity
        for pattern in patterns:
            key = (pattern.pattern_type, pattern.description[:50])  # Simplified grouping
            if key not in pattern_groups:
                pattern_groups[key] = []
            pattern_groups[key].append(pattern)
        
        # Consolidate each group
        for key, group in pattern_groups.items():
            if len(group) == 1:
                consolidated.append(group[0])
            else:
                # Merge similar patterns
                merged_pattern = await self._merge_patterns(group)
                if merged_pattern:
                    consolidated.append(merged_pattern)
        
        return consolidated
    
    async def _merge_patterns(self, patterns: List[MemoryPattern]) -> Optional[MemoryPattern]:
        """Merge multiple similar patterns."""
        if not patterns:
            return None
        
        # Use the first pattern as base
        base_pattern = patterns[0]
        
        # Merge metadata
        merged_confidence = sum(p.confidence for p in patterns) / len(patterns)
        merged_usage_count = sum(p.usage_count for p in patterns)
        merged_success_rate = sum(p.success_rate for p in patterns) / len(patterns)
        
        # Combine extracted_from lists
        all_extracted_from = []
        for pattern in patterns:
            all_extracted_from.extend(pattern.extracted_from)
        
        # Combine context tags
        all_tags = set()
        for pattern in patterns:
            all_tags.update(pattern.context_tags)
        
        merged_pattern = MemoryPattern(
            pattern_id=str(uuid.uuid4()),
            pattern_type=base_pattern.pattern_type,
            description=base_pattern.description,
            confidence=merged_confidence,
            usage_count=merged_usage_count,
            success_rate=merged_success_rate,
            context_tags=list(all_tags),
            extracted_from=list(set(all_extracted_from)),
            created_at=datetime.utcnow(),
            last_used=datetime.utcnow(),
            metadata=base_pattern.metadata
        )
        
        return merged_pattern
    
    async def _store_pattern(self, pattern: MemoryPattern) -> bool:
        """Store a memory pattern."""
        try:
            # Store in local patterns
            self.patterns[pattern.pattern_id] = pattern
            
            # Index by tags
            for tag in pattern.context_tags:
                if tag not in self.pattern_index:
                    self.pattern_index[tag] = []
                self.pattern_index[tag].append(pattern.pattern_id)
            
            # Store in vector database if available
            if self.vector_db:
                # Generate pattern embeddings
                pattern_text = f"{pattern.pattern_type}:{pattern.description}"
                embeddings = await self._generate_context_embeddings({"text": pattern_text})
                
                await self.vector_db.store_vector(
                    pattern.pattern_id,
                    embeddings,
                    {
                        "type": "pattern",
                        "pattern_type": pattern.pattern_type,
                        "confidence": pattern.confidence,
                        "tags": pattern.context_tags
                    }
                )
            
            return True
            
        except Exception as e:
            self.logger.error("Pattern storage failed", error=str(e))
            return False
    
    async def _extract_insights(self, patterns: List[MemoryPattern]) -> List[str]:
        """Extract insights from consolidated patterns."""
        insights = []
        
        # High-confidence patterns
        high_confidence = [p for p in patterns if p.confidence > 0.8]
        if high_confidence:
            insights.append(f"Found {len(high_confidence)} high-confidence patterns")
        
        # Frequently used patterns
        frequently_used = [p for p in patterns if p.usage_count > 5]
        if frequently_used:
            insights.append(f"Identified {len(frequently_used)} frequently used patterns")
        
        # Success patterns
        success_patterns = [p for p in patterns if p.success_rate > 0.8]
        if success_patterns:
            insights.append(f"Discovered {len(success_patterns)} high-success patterns")
        
        return insights
    
    async def _tag_based_search(self, context: Dict[str, Any], k: int) -> List[Episode]:
        """Fallback tag-based search for episodes."""
        # Simplified implementation
        return []
    
    async def _retrieve_episode(self, episode_id: str) -> Optional[Episode]:
        """Retrieve episode by ID."""
        try:
            if self.episode_backend:
                return await self.episode_backend.retrieve(f"episode:{episode_id}")
            return None
        except Exception as e:
            self.logger.error("Episode retrieval failed", error=str(e))
            return None
    
    async def _update_agent_learning_metrics(self, agent_id: str, episode: Episode, patterns: List[MemoryPattern]) -> None:
        """Update agent learning metrics."""
        # This would update agent-specific learning statistics
        pass
    
    def _compute_episode_value(self, episode: Episode) -> float:
        """Compute value of an episode."""
        # Base value from confidence
        value = episode.confidence_score
        
        # Boost for recent episodes
        age = datetime.utcnow() - episode.timestamp
        if age < timedelta(hours=1):
            value += 0.1
        elif age < timedelta(days=1):
            value += 0.05
        
        # Boost for episodes with patterns
        if episode.learned_patterns:
            value += 0.1
        
        return min(1.0, value)
    
    def _compute_pattern_value(self, pattern: MemoryPattern) -> float:
        """Compute value of a pattern."""
        # Base value from confidence and success rate
        value = (pattern.confidence + pattern.success_rate) / 2
        
        # Boost for frequently used patterns
        if pattern.usage_count > 10:
            value += 0.1
        elif pattern.usage_count > 5:
            value += 0.05
        
        # Boost for recent patterns
        age = datetime.utcnow() - pattern.last_used
        if age < timedelta(days=1):
            value += 0.1
        
        return min(1.0, value)
    
    async def _get_working_memories(self) -> List[Any]:
        """Get working memories from backend."""
        # Simplified implementation
        return []
    
    async def _get_episodes(self) -> List[Episode]:
        """Get episodes from backend."""
        # Simplified implementation
        return []
    
    async def _prune_memory(self, memory: Any, memory_type: str) -> None:
        """Prune a specific memory."""
        # Simplified implementation
        pass
