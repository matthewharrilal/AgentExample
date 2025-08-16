"""
Document Analyzer Agent

Specialized agent for document analysis, classification, and structure extraction.
Implements the BaseAgent framework with document-specific capabilities.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.base_agent import (
    BaseAgent, 
    AgentConfig, 
    Capability, 
    CapabilityType,
    AgentMessage, 
    AgentResponse,
    AgentStatus
)
from core.base_agent import AgentCard

logger = __import__("structlog").get_logger(__name__)


class DocumentAnalyzer(BaseAgent):
    """
    Specialized agent for document analysis and processing.
    
    Capabilities:
    - Document classification and categorization
    - Structure extraction and parsing
    - Language detection and processing
    - Content analysis and summarization
    - Metadata extraction and validation
    """
    
    def __init__(self, agent_id: str):
        # Define document analysis capabilities
        capabilities = [
            Capability(
                name="document_classification",
                type=CapabilityType.SKILL,
                description="Classify documents by type, category, and purpose",
                version="1.0.0",
                confidence=0.95,
                parameters={
                    "supported_formats": ["pdf", "docx", "txt", "html"],
                    "classification_methods": ["ml", "rule_based", "hybrid"],
                    "max_document_size": "100MB"
                },
                cost_profile={
                    "estimated_cost": 0.50,
                    "cost_per_page": 0.05,
                    "base_processing_fee": 0.25
                },
                performance_metrics={
                    "avg_accuracy": 0.94,
                    "avg_processing_time": 2.5,
                    "max_concurrent_docs": 10
                }
            ),
            Capability(
                name="structure_extraction",
                type=CapabilityType.SKILL,
                description="Extract document structure, sections, and hierarchy",
                version="1.0.0",
                confidence=0.92,
                parameters={
                    "extraction_methods": ["layout_analysis", "semantic_parsing"],
                    "output_formats": ["json", "xml", "structured_text"],
                    "preserve_formatting": True
                },
                cost_profile={
                    "estimated_cost": 0.75,
                    "cost_per_section": 0.10,
                    "complexity_multiplier": 1.2
                },
                performance_metrics={
                    "avg_accuracy": 0.91,
                    "avg_processing_time": 3.2,
                    "structure_detection_rate": 0.89
                }
            ),
            Capability(
                name="language_detection",
                type=CapabilityType.SKILL,
                description="Detect and process multiple languages in documents",
                version="1.0.0",
                confidence=0.98,
                parameters={
                    "supported_languages": ["en", "es", "fr", "de", "it", "pt", "nl"],
                    "detection_method": "statistical_analysis",
                    "confidence_threshold": 0.8
                },
                cost_profile={
                    "estimated_cost": 0.15,
                    "cost_per_language": 0.05,
                    "multilingual_bonus": 0.10
                },
                performance_metrics={
                    "avg_accuracy": 0.97,
                    "avg_processing_time": 0.8,
                    "language_coverage": 0.95
                }
            ),
            Capability(
                name="content_analysis",
                type=CapabilityType.SKILL,
                description="Analyze document content for themes, topics, and sentiment",
                version="1.0.0",
                confidence=0.88,
                parameters={
                    "analysis_types": ["thematic", "topical", "sentiment", "key_phrases"],
                    "nlp_models": ["bert", "gpt", "custom"],
                    "output_detail_level": "comprehensive"
                },
                cost_profile={
                    "estimated_cost": 1.20,
                    "cost_per_analysis_type": 0.30,
                    "complexity_bonus": 0.25
                },
                performance_metrics={
                    "avg_accuracy": 0.87,
                    "avg_processing_time": 4.5,
                    "insight_generation_rate": 0.82
                }
            ),
            Capability(
                name="metadata_extraction",
                type=CapabilityType.SKILL,
                description="Extract and validate document metadata",
                version="1.0.0",
                confidence=0.96,
                parameters={
                    "metadata_fields": ["title", "author", "date", "version", "keywords"],
                    "validation_rules": ["format_check", "consistency_check", "completeness_check"],
                    "auto_correction": True
                },
                cost_profile={
                    "estimated_cost": 0.30,
                    "cost_per_field": 0.05,
                    "validation_bonus": 0.10
                },
                performance_metrics={
                    "avg_accuracy": 0.95,
                    "avg_processing_time": 1.2,
                    "validation_success_rate": 0.93
                }
            )
        ]
        
        # Create agent configuration
        config = AgentConfig(
            agent_id=agent_id,
            name="Document Analyzer",
            description="Specialized agent for document analysis, classification, and structure extraction",
            capabilities=capabilities,
            orchestrator_url="http://localhost:8080",
            registry_url="http://localhost:8081",
            max_concurrent_tasks=8,
            heartbeat_interval=30,
            timeout_seconds=600,
            retry_attempts=3
        )
        
        super().__init__(config)
        
        # Document-specific state
        self.current_documents: Dict[str, Dict[str, Any]] = {}
        self.processing_queue: List[str] = []
        self.analysis_cache: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Document Analyzer agent initialized", agent_id=agent_id)
    
    async def process_message(self, message: AgentMessage) -> AgentResponse:
        """
        Process incoming messages for document analysis tasks.
        
        Args:
            message: Incoming message with document analysis request
            
        Returns:
            Response with analysis results
        """
        start_time = datetime.utcnow()
        
        try:
            self.logger.info("Processing document analysis message", 
                           message_id=message.id,
                           message_type=message.type)
            
            # Update agent status
            self.status = AgentStatus.BUSY
            
            # Process based on message type
            if message.type == "document_analysis_request":
                response = await self._handle_analysis_request(message)
            elif message.type == "document_classification":
                response = await self._handle_classification_request(message)
            elif message.type == "structure_extraction":
                response = await self._handle_structure_request(message)
            elif message.type == "content_analysis":
                response = await self._handle_content_analysis(message)
            elif message.type == "metadata_extraction":
                response = await self._handle_metadata_request(message)
            else:
                response = AgentResponse(
                    message_id=message.id,
                    success=False,
                    error=f"Unknown message type: {message.type}",
                    confidence=0.0,
                    cost=0.0,
                    execution_time=0.0
                )
            
            # Update metrics
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            response.execution_time = execution_time
            
            # Update performance metrics
            self._update_performance_metrics(response.success, execution_time)
            
            # Reset status if no current tasks
            if not self.current_tasks:
                self.status = AgentStatus.READY
            
            return response
            
        except Exception as e:
            self.logger.error("Message processing failed", 
                            message_id=message.id,
                            error=str(e))
            
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _handle_analysis_request(self, message: AgentMessage) -> AgentResponse:
        """Handle comprehensive document analysis request."""
        try:
            content = message.content
            document_data = content.get("document", {})
            analysis_types = content.get("analysis_types", ["classification", "structure", "content"])
            
            # Add to processing queue
            task_id = str(len(self.processing_queue) + 1)
            self.processing_queue.append(task_id)
            self.current_tasks.add(task_id)
            
            # Perform requested analyses
            results = {}
            total_cost = 0.0
            confidence_scores = []
            
            for analysis_type in analysis_types:
                if analysis_type == "classification":
                    classification_result = await self._perform_classification(document_data)
                    results["classification"] = classification_result
                    total_cost += 0.50
                    confidence_scores.append(classification_result.get("confidence", 0.0))
                
                elif analysis_type == "structure":
                    structure_result = await self._perform_structure_extraction(document_data)
                    results["structure"] = structure_result
                    total_cost += 0.75
                    confidence_scores.append(structure_result.get("confidence", 0.0))
                
                elif analysis_type == "content":
                    content_result = await self._perform_content_analysis(document_data)
                    results["content"] = content_result
                    total_cost += 1.20
                    confidence_scores.append(content_result.get("confidence", 0.0))
                
                elif analysis_type == "metadata":
                    metadata_result = await self._perform_metadata_extraction(document_data)
                    results["metadata"] = metadata_result
                    total_cost += 0.30
                    confidence_scores.append(metadata_result.get("confidence", 0.0))
            
            # Calculate overall confidence
            overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
            
            # Store results in cache
            cache_key = f"analysis_{message.id}"
            self.analysis_cache[cache_key] = {
                "results": results,
                "timestamp": datetime.utcnow().isoformat(),
                "cost": total_cost
            }
            
            # Remove from processing queue
            if task_id in self.processing_queue:
                self.processing_queue.remove(task_id)
            self.current_tasks.discard(task_id)
            
            return AgentResponse(
                message_id=message.id,
                success=True,
                data={
                    "analysis_results": results,
                    "overall_confidence": overall_confidence,
                    "total_cost": total_cost,
                    "cache_key": cache_key
                },
                confidence=overall_confidence,
                cost=total_cost,
                execution_time=0.0
            )
            
        except Exception as e:
            self.logger.error("Analysis request handling failed", error=str(e))
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _handle_classification_request(self, message: AgentMessage) -> AgentResponse:
        """Handle document classification request."""
        try:
            content = message.content
            document_data = content.get("document", {})
            
            result = await self._perform_classification(document_data)
            
            return AgentResponse(
                message_id=message.id,
                success=True,
                data=result,
                confidence=result.get("confidence", 0.0),
                cost=0.50,
                execution_time=0.0
            )
            
        except Exception as e:
            self.logger.error("Classification request handling failed", error=str(e))
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _handle_structure_request(self, message: AgentMessage) -> AgentResponse:
        """Handle structure extraction request."""
        try:
            content = message.content
            document_data = content.get("document", {})
            
            result = await self._perform_structure_extraction(document_data)
            
            return AgentResponse(
                message_id=message.id,
                success=True,
                data=result,
                confidence=result.get("confidence", 0.0),
                cost=0.75,
                execution_time=0.0
            )
            
        except Exception as e:
            self.logger.error("Structure request handling failed", error=str(e))
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _handle_content_analysis(self, message: AgentMessage) -> AgentResponse:
        """Handle content analysis request."""
        try:
            content = message.content
            document_data = content.get("document", {})
            
            result = await self._perform_content_analysis(document_data)
            
            return AgentResponse(
                message_id=message.id,
                success=True,
                data=result,
                confidence=result.get("confidence", 0.0),
                cost=1.20,
                execution_time=0.0
            )
            
        except Exception as e:
            self.logger.error("Content analysis handling failed", error=str(e))
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _handle_metadata_request(self, message: AgentMessage) -> AgentResponse:
        """Handle metadata extraction request."""
        try:
            content = message.content
            document_data = content.get("document", {})
            
            result = await self._perform_metadata_extraction(document_data)
            
            return AgentResponse(
                message_id=message.id,
                success=True,
                data=result,
                confidence=result.get("confidence", 0.0),
                cost=0.30,
                execution_time=0.0
            )
            
        except Exception as e:
            self.logger.error("Metadata request handling failed", error=str(e))
            return AgentResponse(
                message_id=message.id,
                success=False,
                error=str(e),
                confidence=0.0,
                cost=0.0,
                execution_time=0.0
            )
    
    async def _perform_classification(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform document classification."""
        # Simulated classification logic
        document_type = document_data.get("type", "unknown")
        content = document_data.get("content", "")
        
        # Simple classification based on content keywords
        if "contract" in content.lower() or "agreement" in content.lower():
            category = "legal_document"
            confidence = 0.95
        elif "financial" in content.lower() or "budget" in content.lower():
            category = "financial_document"
            confidence = 0.92
        elif "report" in content.lower() or "analysis" in content.lower():
            category = "report_document"
            confidence = 0.88
        else:
            category = "general_document"
            confidence = 0.75
        
        return {
            "document_type": document_type,
            "category": category,
            "confidence": confidence,
            "classification_method": "keyword_analysis",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _perform_structure_extraction(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform document structure extraction."""
        # Simulated structure extraction
        content = document_data.get("content", "")
        
        # Simple structure detection
        sections = []
        lines = content.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if line and line.isupper() and len(line) < 100:
                current_section = {
                    "title": line,
                    "level": 1,
                    "content": []
                }
                sections.append(current_section)
            elif current_section and line:
                current_section["content"].append(line)
        
        return {
            "sections": sections,
            "total_sections": len(sections),
            "confidence": 0.91,
            "extraction_method": "layout_analysis",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _perform_content_analysis(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform content analysis."""
        # Simulated content analysis
        content = document_data.get("content", "")
        
        # Simple analysis
        word_count = len(content.split())
        sentence_count = len(content.split('.'))
        paragraph_count = len(content.split('\n\n'))
        
        # Extract key phrases (simplified)
        key_phrases = []
        words = content.lower().split()
        for i, word in enumerate(words):
            if len(word) > 5 and word not in ["the", "and", "for", "with", "this", "that"]:
                if i < len(words) - 1:
                    phrase = f"{word} {words[i+1]}"
                    key_phrases.append(phrase)
        
        # Limit key phrases
        key_phrases = key_phrases[:10]
        
        return {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "key_phrases": key_phrases,
            "confidence": 0.87,
            "analysis_method": "statistical_analysis",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _perform_metadata_extraction(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform metadata extraction."""
        # Simulated metadata extraction
        metadata = {
            "title": document_data.get("title", "Untitled Document"),
            "author": document_data.get("author", "Unknown"),
            "creation_date": document_data.get("creation_date", datetime.utcnow().isoformat()),
            "version": document_data.get("version", "1.0"),
            "keywords": document_data.get("keywords", []),
            "format": document_data.get("format", "text"),
            "size": len(str(document_data.get("content", "")))
        }
        
        return {
            "metadata": metadata,
            "confidence": 0.95,
            "extraction_method": "field_extraction",
            "validation_status": "validated",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _update_performance_metrics(self, success: bool, execution_time: float):
        """Update agent performance metrics."""
        self.metrics.total_tasks_processed += 1
        
        if success:
            self.metrics.successful_tasks += 1
        else:
            self.metrics.failed_tasks += 1
        
        # Update average response time
        if self.metrics.total_tasks_processed == 1:
            self.metrics.average_response_time = execution_time
        else:
            self.metrics.average_response_time = (
                (self.metrics.average_response_time * (self.metrics.total_tasks_processed - 1) + 
                 execution_time) / self.metrics.total_tasks_processed
            )
    
    async def connect_to_orchestrator(self, orchestrator):
        """Connect to orchestrator (placeholder for demonstration)."""
        self.logger.info("Connected to orchestrator", agent_id=self.agent_id)
    
    def get_current_load(self) -> float:
        """Get current agent load (0.0 to 1.0)."""
        return len(self.current_tasks) / self.config.max_concurrent_tasks
