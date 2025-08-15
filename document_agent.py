"""
Document Intelligence Agent - Production-Ready AI Agent System
Demonstrating Dave Ebbelaar's philosophy: "Most effective AI agents aren't actually 
that agentic at all - they're mostly deterministic software with strategic LLM calls 
placed exactly where they add value."

This implementation shows the seven fundamental building blocks working together:
1. Intelligence Component (LLM reasoning)
2. Memory System (three-tier architecture)
3. Tools Module (document processing utilities)
4. Storage Layer (multi-tier storage)
5. Output Structuring (Pydantic models)
6. Logic Control (deterministic routing)
7. Human Interface (human-in-the-loop)
"""

import os
import json
import logging
import asyncio
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import sqlite3
import yaml
import openai
from pydantic import BaseModel, Field, validator
import chromadb
from chromadb.config import Settings
import redis
import fitz  # PyMuPDF for PDF processing
from PIL import Image
import pytesseract

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# 1. OUTPUT STRUCTURING (Pydantic Models)
# ============================================================================

class DocumentMetadata(BaseModel):
    """Structured document metadata"""
    id: str
    filename: str
    file_type: str
    file_size: int
    created_at: datetime
    processed_at: Optional[datetime] = None
    document_type: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    
    @validator('id')
    def validate_id(cls, v):
        if not v or len(v) < 8:
            raise ValueError('ID must be at least 8 characters')
        return v

class ExtractionResult(BaseModel):
    """Structured extraction results"""
    document_id: str
    extraction_type: str
    content: Dict[str, Any]
    confidence: float
    extracted_at: datetime
    metadata: Dict[str, Any] = {}

class AnalysisReport(BaseModel):
    """Comprehensive analysis report"""
    document_id: str
    summary: str
    key_entities: List[Dict[str, Any]]
    action_items: List[str]
    risk_factors: List[str]
    confidence_scores: Dict[str, float]
    processing_time: float
    token_usage: Dict[str, int]

class ProcessingResult(BaseModel):
    """Complete processing result"""
    success: bool
    document_metadata: DocumentMetadata
    extractions: List[ExtractionResult]
    analysis: Optional[AnalysisReport] = None
    errors: List[str] = []
    warnings: List[str] = []

# ============================================================================
# 2. STORAGE LAYER (Multi-tier storage)
# ============================================================================

class StorageManager:
    """Manages SQLite, file system, vector store, and Redis cache"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.db_path = config['storage']['database_path']
        self.doc_store_path = Path(config['storage']['document_store_path'])
        self.vector_store_path = config['storage']['vector_store_path']
        
        # Ensure directories exist
        self.doc_store_path.mkdir(parents=True, exist_ok=True)
        Path(self.vector_store_path).mkdir(parents=True, exist_ok=True)
        
        # Initialize storage systems
        self._init_database()
        self._init_vector_store()
        self._init_cache()
    
    def _init_database(self):
        """Initialize SQLite database with schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Documents table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                created_at TIMESTAMP NOT NULL,
                processed_at TIMESTAMP,
                document_type TEXT,
                confidence REAL DEFAULT 0.0
            )
        ''')
        
        # Extractions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS extractions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL,
                extraction_type TEXT NOT NULL,
                content TEXT NOT NULL,
                confidence REAL NOT NULL,
                extracted_at TIMESTAMP NOT NULL,
                metadata TEXT,
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
        ''')
        
        # Processing logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processing_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL,
                step TEXT NOT NULL,
                status TEXT NOT NULL,
                details TEXT,
                timestamp TIMESTAMP NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
    
    def _init_vector_store(self):
        """Initialize ChromaDB for semantic search"""
        try:
            self.chroma_client = chromadb.PersistentClient(
                path=self.vector_store_path,
                settings=Settings(anonymized_telemetry=False)
            )
            self.documents_collection = self.chroma_client.get_or_create_collection(
                name="documents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("Vector store initialized successfully")
        except Exception as e:
            logger.warning(f"Vector store initialization failed: {e}")
            self.chroma_client = None
    
    def _init_cache(self):
        """Initialize Redis cache (fallback to dict if Redis unavailable)"""
        try:
            self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
            self.redis_client.ping()
            logger.info("Redis cache initialized successfully")
        except:
            self.redis_client = None
            self.memory_cache = {}
            logger.info("Using in-memory cache (Redis unavailable)")
    
    def store_document(self, metadata: DocumentMetadata, file_path: str):
        """Store document metadata and copy file"""
        # Store in SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO documents 
            (id, filename, file_type, file_size, created_at, processed_at, document_type, confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metadata.id, metadata.filename, metadata.file_type, metadata.file_size,
            metadata.created_at.isoformat(), metadata.processed_at.isoformat() if metadata.processed_at else None,
            metadata.document_type, metadata.confidence
        ))
        conn.commit()
        conn.close()
        
        # Copy file to document store
        dest_path = self.doc_store_path / f"{metadata.id}_{metadata.filename}"
        import shutil
        shutil.copy2(file_path, dest_path)
        
        # Store in vector store for semantic search
        if self.chroma_client:
            try:
                # Simple text embedding (in production, use proper embedding model)
                text_content = self._extract_text_from_file(file_path)
                self.documents_collection.add(
                    documents=[text_content[:1000]],  # First 1000 chars
                    metadatas=[{"id": metadata.id, "type": metadata.document_type}],
                    ids=[metadata.id]
                )
            except Exception as e:
                logger.warning(f"Vector storage failed: {e}")
    
    def _extract_text_from_file(self, file_path: str) -> str:
        """Extract text content from file for vector storage"""
        try:
            if file_path.endswith('.txt'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            elif file_path.endswith('.pdf'):
                doc = fitz.open(file_path)
                text = ""
                for page in doc:
                    text += page.get_text()
                doc.close()
                return text
            else:
                return f"File: {file_path}"
        except Exception as e:
            logger.warning(f"Text extraction failed: {e}")
            return f"File: {file_path}"

# ============================================================================
# 3. TOOLS MODULE (Document processing utilities)
# ============================================================================

class DocumentTools:
    """Practical document processing tools - deterministic operations"""
    
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extract text from PDF using PyMuPDF"""
        try:
            doc = fitz.open(file_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except Exception as e:
            logger.error(f"PDF text extraction failed: {e}")
            return ""
    
    @staticmethod
    def parse_table_data(document: bytes) -> List[Dict[str, Any]]:
        """Parse table data from document (simplified implementation)"""
        # This would use libraries like tabula-py for PDFs or pandas for CSVs
        # For now, return empty list as placeholder
        return []
    
    @staticmethod
    def detect_language(text: str) -> str:
        """Simple language detection based on common patterns"""
        # In production, use proper language detection library
        if any(char in text for char in 'áéíóúñü'):
            return 'es'
        elif any(char in text for char in 'àâäéèêëïîôöùûüÿç'):
            return 'fr'
        elif any(char in text for char in 'äöüß'):
            return 'de'
        else:
            return 'en'
    
    @staticmethod
    def extract_metadata(file_path: str) -> Dict[str, Any]:
        """Extract file metadata"""
        path = Path(file_path)
        stat = path.stat()
        
        return {
            'filename': path.name,
            'file_type': path.suffix.lower(),
            'file_size': stat.st_size,
            'created_at': datetime.fromtimestamp(stat.st_ctime),
            'modified_at': datetime.fromtimestamp(stat.st_mtime)
        }
    
    @staticmethod
    def validate_document_structure(doc_type: str, content: Dict[str, Any]) -> bool:
        """Validate document structure based on type"""
        if doc_type == 'contract':
            required_fields = ['parties', 'terms', 'dates']
        elif doc_type == 'invoice':
            required_fields = ['vendor', 'amount', 'line_items']
        elif doc_type == 'report':
            required_fields = ['title', 'summary', 'findings']
        else:
            return True  # Unknown type, assume valid
        
        return all(field in content for field in required_fields)

# ============================================================================
# 4. INTELLIGENCE COMPONENT (LLM reasoning)
# ============================================================================

class IntelligenceComponent:
    """Core LLM reasoning - the only place where actual "thinking" happens"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = openai.OpenAI()
        self.cache = {}
        
        # Set API key from environment
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            logger.warning("OPENAI_API_KEY not set - LLM calls will fail")
        else:
            self.client.api_key = api_key
    
    def analyze_text(self, text: str, analysis_type: str) -> Dict[str, Any]:
        """Analyze text using LLM with specific task"""
        cache_key = f"{hashlib.md5(text.encode()).hexdigest()}_{analysis_type}"
        
        # Check cache first
        if cache_key in self.cache:
            logger.info(f"Cache hit for {analysis_type} analysis")
            return self.cache[cache_key]
        
        try:
            temperature = self.config['llm']['temperature_by_task'].get(analysis_type, 0.3)
            model = self.config['llm']['primary_model']
            
            if analysis_type == 'classification':
                prompt = f"""
                Analyze this document and classify it. Return JSON with:
                - document_type: contract, invoice, report, email, or other
                - confidence: 0.0-1.0
                - key_characteristics: list of main features
                - suggested_extractions: what information to extract
                
                Document content:
                {text[:2000]}...
                """
            elif analysis_type == 'extraction':
                prompt = f"""
                Extract key information from this document. Return JSON with:
                - entities: people, organizations, dates, amounts
                - key_points: main topics and findings
                - action_items: required actions or next steps
                - risk_factors: potential issues or concerns
                
                Document content:
                {text[:2000]}...
                """
            else:
                prompt = f"Analyze this text for {analysis_type}: {text[:2000]}..."
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=1000
            )
            
            result = response.choices[0].message.content
            # Parse JSON response
            try:
                parsed_result = json.loads(result)
                # Cache the result
                self.cache[cache_key] = parsed_result
                return parsed_result
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse LLM response as JSON: {result}")
                return {"error": "Failed to parse LLM response", "raw_response": result}
                
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return {"error": str(e)}
    
    def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, Any]:
        """Extract specific entity types from text"""
        prompt = f"""
        Extract the following entity types from this text: {', '.join(entity_types)}
        Return as JSON with each entity type as a key containing a list of found entities.
        
        Text: {text[:2000]}...
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.config['llm']['primary_model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=800
            )
            
            result = response.choices[0].message.content
            return json.loads(result)
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            return {"error": str(e)}
    
    def summarize(self, text: str, max_length: int = 200) -> str:
        """Generate summary of text"""
        prompt = f"Summarize this text in {max_length} characters or less: {text[:3000]}..."
        
        try:
            response = self.client.chat.completions.create(
                model=self.config['llm']['primary_model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            return f"Summary generation failed: {str(e)}"

# ============================================================================
# 5. MEMORY SYSTEM (Three-tier architecture)
# ============================================================================

class MemorySystem:
    """Three-tier memory: Working, Session, and Persistent"""
    
    def __init__(self):
        # Working Memory: Current document processing context
        self.working_memory = {}
        
        # Session Memory: Cross-document insights within session
        self.session_memory = {
            'processed_documents': [],
            'common_patterns': {},
            'extraction_confidence': {}
        }
        
        # Persistent Memory: Historical patterns and learned extractors
        self.persistent_memory = {
            'document_type_patterns': {},
            'extraction_templates': {},
            'validation_rules': {}
        }
    
    def update_working_memory(self, doc_id: str, context: Dict[str, Any]):
        """Update working memory for current document"""
        self.working_memory[doc_id] = {
            'context': context,
            'timestamp': datetime.now(),
            'processing_steps': []
        }
    
    def add_session_insight(self, insight_type: str, data: Any):
        """Add cross-document insight to session memory"""
        if insight_type not in self.session_memory:
            self.session_memory[insight_type] = []
        self.session_memory[insight_type].append({
            'data': data,
            'timestamp': datetime.now()
        })
    
    def retrieve_relevant_memory(self, query: str, memory_type: str = 'all') -> List[Any]:
        """Retrieve relevant memory based on query"""
        results = []
        
        if memory_type in ['all', 'working']:
            for doc_id, memory in self.working_memory.items():
                if query.lower() in str(memory).lower():
                    results.append(('working', doc_id, memory))
        
        if memory_type in ['all', 'session']:
            for key, values in self.session_memory.items():
                for item in values:
                    if query.lower() in str(item).lower():
                        results.append(('session', key, item))
        
        if memory_type in ['all', 'persistent']:
            for key, values in self.persistent_memory.items():
                if query.lower() in str(values).lower():
                    results.append(('persistent', key, values))
        
        return results

# ============================================================================
# 6. LOGIC CONTROL (Deterministic routing and decision logic)
# ============================================================================

class LogicController:
    """Deterministic routing and decision logic"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.confidence_threshold = config['workflows']['confidence_threshold']
        self.human_review_threshold = config['workflows']['human_review_threshold']
    
    def classify_document(self, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Classify document type using rules and LLM"""
        # Rule-based classification first (deterministic)
        if 'contract' in content.lower() or 'agreement' in content.lower():
            doc_type = 'contract'
            confidence = 0.9
        elif 'invoice' in content.lower() or 'bill' in content.lower():
            doc_type = 'invoice'
            confidence = 0.85
        elif 'report' in content.lower() or 'analysis' in content.lower():
            doc_type = 'report'
            confidence = 0.8
        elif '@' in content and ('subject:' in content.lower() or 'from:' in content.lower()):
            doc_type = 'email'
            confidence = 0.9
        else:
            # Use LLM for uncertain cases
            doc_type = 'unknown'
            confidence = 0.5
        
        return {
            'document_type': doc_type,
            'confidence': confidence,
            'requires_human_review': confidence < self.human_review_threshold
        }
    
    def select_processing_pipeline(self, doc_type: str, confidence: float) -> List[str]:
        """Select processing steps based on document type and confidence"""
        pipelines = {
            'contract': ['extract_parties', 'extract_terms', 'extract_dates', 'validate_obligations'],
            'invoice': ['extract_vendor', 'extract_amounts', 'extract_line_items', 'validate_totals'],
            'report': ['extract_summary', 'extract_findings', 'extract_recommendations'],
            'email': ['extract_sender', 'extract_subject', 'extract_action_items', 'analyze_sentiment']
        }
        
        base_pipeline = pipelines.get(doc_type, ['general_extraction'])
        
        # Add validation steps for low confidence
        if confidence < self.confidence_threshold:
            base_pipeline.append('human_review')
        
        return base_pipeline
    
    def should_escalate_to_human(self, extraction_result: ExtractionResult) -> bool:
        """Determine if human review is needed"""
        return (
            extraction_result.confidence < self.human_review_threshold or
            'error' in extraction_result.content or
            extraction_result.content.get('validation_failed', False)
        )

# ============================================================================
# 7. HUMAN INTERFACE (Human-in-the-loop capabilities)
# ============================================================================

class HumanInterface:
    """Human-in-the-loop capabilities for validation and correction"""
    
    def __init__(self):
        self.review_queue = []
        self.feedback_history = []
    
    def add_to_review_queue(self, extraction_result: ExtractionResult, reason: str):
        """Add extraction result to human review queue"""
        review_item = {
            'extraction_id': extraction_result.document_id,
            'extraction_type': extraction_result.extraction_type,
            'content': extraction_result.content,
            'confidence': extraction_result.confidence,
            'reason': reason,
            'timestamp': datetime.now(),
            'status': 'pending'
        }
        self.review_queue.append(review_item)
        logger.info(f"Added to human review queue: {extraction_result.extraction_type}")
    
    def get_review_queue(self, priority: str = 'all') -> List[Dict[str, Any]]:
        """Get items from review queue"""
        if priority == 'high':
            return [item for item in self.review_queue if item['confidence'] < 0.4]
        elif priority == 'medium':
            return [item for item in self.review_queue if 0.4 <= item['confidence'] < 0.6]
        else:
            return self.review_queue
    
    def submit_human_feedback(self, extraction_id: str, feedback: Dict[str, Any]):
        """Submit human feedback for extraction correction"""
        feedback_record = {
            'extraction_id': extraction_id,
            'feedback': feedback,
            'timestamp': datetime.now(),
            'reviewer': feedback.get('reviewer', 'unknown')
        }
        self.feedback_history.append(feedback_record)
        
        # Update review queue status
        for item in self.review_queue:
            if item['extraction_id'] == extraction_id:
                item['status'] = 'reviewed'
                item['human_correction'] = feedback
                break
        
        logger.info(f"Human feedback submitted for {extraction_id}")

# ============================================================================
# MAIN AGENT CLASS (Orchestrates all building blocks)
# ============================================================================

class DocumentIntelligenceAgent:
    """Main agent that coordinates all building blocks and workflows"""
    
    def __init__(self, config_path: str = "config.yaml"):
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize all building blocks
        self.storage = StorageManager(self.config)
        self.tools = DocumentTools()
        self.intelligence = IntelligenceComponent(self.config)
        self.memory = MemorySystem()
        self.logic = LogicController(self.config)
        self.human_interface = HumanInterface()
        
        # Processing state
        self.processing_jobs = {}
        self.job_counter = 0
        
        logger.info("Document Intelligence Agent initialized successfully")
    
    def process_document(self, file_path: str, options: Dict[str, Any] = None) -> ProcessingResult:
        """Process a single document through the complete pipeline"""
        start_time = datetime.now()
        
        if options is None:
            options = {}
        
        try:
            # Generate document ID
            doc_id = hashlib.md5(f"{file_path}_{start_time.isoformat()}".encode()).hexdigest()
            
            # Extract metadata
            metadata_dict = self.tools.extract_metadata(file_path)
            metadata = DocumentMetadata(
                id=doc_id,
                filename=metadata_dict['filename'],
                file_type=metadata_dict['file_type'],
                file_size=metadata_dict['file_size'],
                created_at=metadata_dict['created_at'],
                processed_at=start_time
            )
            
            # Update working memory
            self.memory.update_working_memory(doc_id, {
                'file_path': file_path,
                'options': options,
                'start_time': start_time
            })
            
            # Extract text content
            if metadata.file_type == '.pdf':
                content = self.tools.extract_text_from_pdf(file_path)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            # Document classification
            classification = self.logic.classify_document(content, metadata_dict)
            metadata.document_type = classification['document_type']
            metadata.confidence = classification['confidence']
            
            # Select processing pipeline
            pipeline = self.logic.select_processing_pipeline(
                classification['document_type'], 
                classification['confidence']
            )
            
            # Execute processing pipeline
            extractions = []
            for step in pipeline:
                try:
                    if step == 'extract_parties':
                        result = self._extract_parties(content)
                    elif step == 'extract_terms':
                        result = self._extract_terms(content)
                    elif step == 'extract_dates':
                        result = self._extract_dates(content)
                    elif step == 'extract_vendor':
                        result = self._extract_vendor(content)
                    elif step == 'extract_amounts':
                        result = self._extract_amounts(content)
                    elif step == 'extract_summary':
                        result = self._extract_summary(content)
                    elif step == 'human_review':
                        # Add to human review queue if needed
                        continue
                    else:
                        result = self._general_extraction(content, step)
                    
                    if result:
                        extractions.append(result)
                        
                        # Check if human review is needed
                        if self.logic.should_escalate_to_human(result):
                            self.human_interface.add_to_review_queue(
                                result, 
                                f"Low confidence: {result.confidence}"
                            )
                
                except Exception as e:
                    logger.error(f"Pipeline step {step} failed: {e}")
                    continue
            
            # Generate analysis report
            analysis = None
            if extractions:
                analysis = self._generate_analysis_report(
                    doc_id, content, extractions, start_time
                )
            
            # Store document and results
            self.storage.store_document(metadata, file_path)
            
            # Update session memory
            self.memory.add_session_insight('processed_documents', {
                'doc_id': doc_id,
                'doc_type': metadata.document_type,
                'processing_time': (datetime.now() - start_time).total_seconds()
            })
            
            # Create processing result
            result = ProcessingResult(
                success=True,
                document_metadata=metadata,
                extractions=extractions,
                analysis=analysis,
                errors=[],
                warnings=[]
            )
            
            logger.info(f"Document processed successfully: {doc_id}")
            return result
            
        except Exception as e:
            logger.error(f"Document processing failed: {e}")
            return ProcessingResult(
                success=False,
                document_metadata=metadata if 'metadata' in locals() else None,
                extractions=[],
                analysis=None,
                errors=[str(e)],
                warnings=[]
            )
    
    def _extract_parties(self, content: str) -> ExtractionResult:
        """Extract parties from contract content"""
        result = self.intelligence.extract_entities(content, ['people', 'organizations'])
        return ExtractionResult(
            document_id="temp",
            extraction_type="parties",
            content=result,
            confidence=result.get('confidence', 0.7),
            extracted_at=datetime.now()
        )
    
    def _extract_terms(self, content: str) -> ExtractionResult:
        """Extract terms and conditions"""
        result = self.intelligence.analyze_text(content, 'extraction')
        return ExtractionResult(
            document_id="temp",
            extraction_type="terms",
            content=result,
            confidence=result.get('confidence', 0.7),
            extracted_at=datetime.now()
        )
    
    def _extract_dates(self, content: str) -> ExtractionResult:
        """Extract dates and temporal references"""
        result = self.intelligence.extract_entities(content, ['dates'])
        return ExtractionResult(
            document_id="temp",
            extraction_type="dates",
            content=result,
            confidence=result.get('confidence', 0.8),
            extracted_at=datetime.now()
        )
    
    def _extract_vendor(self, content: str) -> ExtractionResult:
        """Extract vendor information from invoice"""
        result = self.intelligence.extract_entities(content, ['organizations'])
        return ExtractionResult(
            document_id="temp",
            extraction_type="vendor",
            content=result,
            confidence=result.get('confidence', 0.8),
            extracted_at=datetime.now()
        )
    
    def _extract_amounts(self, content: str) -> ExtractionResult:
        """Extract monetary amounts from invoice"""
        # Simple regex-based extraction (deterministic)
        import re
        amounts = re.findall(r'\$[\d,]+\.?\d*', content)
        return ExtractionResult(
            document_id="temp",
            extraction_type="amounts",
            content={'amounts': amounts, 'total': amounts[-1] if amounts else None},
            confidence=0.9 if amounts else 0.3,
            extracted_at=datetime.now()
        )
    
    def _extract_summary(self, content: str) -> ExtractionResult:
        """Extract summary from report"""
        summary = self.intelligence.summarize(content, 200)
        return ExtractionResult(
            document_id="temp",
            extraction_type="summary",
            content={'summary': summary},
            confidence=0.8,
            extracted_at=datetime.now()
        )
    
    def _general_extraction(self, content: str, extraction_type: str) -> ExtractionResult:
        """General extraction for unknown types"""
        result = self.intelligence.analyze_text(content, 'extraction')
        return ExtractionResult(
            document_id="temp",
            extraction_type=extraction_type,
            content=result,
            confidence=result.get('confidence', 0.6),
            extracted_at=datetime.now()
        )
    
    def _generate_analysis_report(self, doc_id: str, content: str, 
                                extractions: List[ExtractionResult], 
                                start_time: datetime) -> AnalysisReport:
        """Generate comprehensive analysis report"""
        # Combine all extractions
        all_content = {}
        for extraction in extractions:
            all_content[extraction.extraction_type] = extraction.content
        
        # Generate summary using LLM
        summary = self.intelligence.summarize(content, 300)
        
        # Extract key entities
        entities = self.intelligence.extract_entities(content, ['people', 'organizations', 'dates', 'amounts'])
        
        # Generate action items
        action_items = self._extract_action_items(content, all_content)
        
        # Calculate confidence scores
        confidence_scores = {
            extraction.extraction_type: extraction.confidence 
            for extraction in extractions
        }
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return AnalysisReport(
            document_id=doc_id,
            summary=summary,
            key_entities=entities.get('entities', []),
            action_items=action_items,
            risk_factors=[],
            confidence_scores=confidence_scores,
            processing_time=processing_time,
            token_usage={'input': 0, 'output': 0}  # Would track actual usage
        )
    
    def _extract_action_items(self, content: str, extractions: Dict[str, Any]) -> List[str]:
        """Extract action items from content and extractions"""
        prompt = f"""
        Based on this content and extractions, identify specific action items.
        Return as a list of actionable tasks.
        
        Content: {content[:1000]}...
        Extractions: {extractions}
        """
        
        try:
            response = self.intelligence.client.chat.completions.create(
                model=self.config['llm']['primary_model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300
            )
            
            result = response.choices[0].message.content
            # Parse action items (simplified)
            if 'action items' in result.lower():
                return [item.strip() for item in result.split('\n') if item.strip()]
            else:
                return [result]
        except Exception as e:
            logger.warning(f"Action item extraction failed: {e}")
            return []
    
    def batch_process(self, file_paths: List[str], options: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process multiple documents in batch"""
        if options is None:
            options = {}
        
        job_id = f"batch_{self.job_counter}"
        self.job_counter += 1
        
        self.processing_jobs[job_id] = {
            'status': 'processing',
            'total': len(file_paths),
            'completed': 0,
            'results': [],
            'start_time': datetime.now()
        }
        
        # Process documents (could be parallelized)
        for file_path in file_paths:
            try:
                result = self.process_document(file_path, options)
                self.processing_jobs[job_id]['results'].append(result)
                self.processing_jobs[job_id]['completed'] += 1
            except Exception as e:
                logger.error(f"Batch processing failed for {file_path}: {e}")
                self.processing_jobs[job_id]['results'].append({
                    'file_path': file_path,
                    'error': str(e)
                })
        
        self.processing_jobs[job_id]['status'] = 'completed'
        
        return {
            'job_id': job_id,
            'status': 'completed',
            'total_processed': len(file_paths),
            'successful': len([r for r in self.processing_jobs[job_id]['results'] if r.get('success', False)]),
            'failed': len([r for r in self.processing_jobs[job_id]['results'] if not r.get('success', False)])
        }
    
    def get_processing_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a processing job"""
        if job_id in self.processing_jobs:
            job = self.processing_jobs[job_id]
            return {
                'job_id': job_id,
                'status': job['status'],
                'total': job['total'],
                'completed': job['completed'],
                'start_time': job['start_time'].isoformat(),
                'elapsed_time': (datetime.now() - job['start_time']).total_seconds()
            }
        else:
            return {'error': 'Job not found'}
    
    def get_human_review_queue(self, priority: str = 'all') -> List[Dict[str, Any]]:
        """Get items requiring human review"""
        return self.human_interface.get_review_queue(priority)
    
    def submit_human_feedback(self, extraction_id: str, feedback: Dict[str, Any]):
        """Submit human feedback for extraction correction"""
        self.human_interface.submit_human_feedback(extraction_id, feedback)

# ============================================================================
# EXAMPLE USAGE AND DEMONSTRATION
# ============================================================================

def main():
    """Demonstrate the agent system in action"""
    
    # Initialize the agent
    print("🚀 Initializing Document Intelligence Agent...")
    agent = DocumentIntelligenceAgent()
    
    # Example: Process a sample document
    print("\n📄 Processing sample document...")
    
    # Create a sample text file for demonstration
    sample_content = """
    SERVICE AGREEMENT
    
    This agreement is made between:
    - Company A (Provider)
    - Company B (Client)
    
    Effective Date: January 1, 2024
    Term: 12 months
    
    Services: Software development and maintenance
    Payment: $50,000 per month
    
    Obligations:
    - Provider shall deliver software updates monthly
    - Client shall provide feedback within 5 business days
    - Both parties shall maintain confidentiality
    """
    
    with open("sample_contract.txt", "w") as f:
        f.write(sample_content)
    
    # Process the document
    result = agent.process_document("sample_contract.txt", {
        "extract_entities": True,
        "generate_summary": True,
        "identify_obligations": True
    })
    
    # Display results
    print(f"\n✅ Processing completed: {result.success}")
    print(f"📋 Document type: {result.document_metadata.document_type}")
    print(f"🎯 Confidence: {result.document_metadata.confidence}")
    print(f"🔍 Extractions: {len(result.extractions)}")
    
    for extraction in result.extractions:
        print(f"  - {extraction.extraction_type}: {extraction.confidence}")
    
    if result.analysis:
        print(f"\n📊 Analysis Summary:")
        print(f"  Summary: {result.analysis.summary[:100]}...")
        print(f"  Action Items: {len(result.analysis.action_items)}")
        print(f"  Processing Time: {result.analysis.processing_time:.2f}s")
    
    # Check human review queue
    review_queue = agent.get_human_review_queue()
    if review_queue:
        print(f"\n👥 Human Review Required: {len(review_queue)} items")
    
    # Clean up
    os.remove("sample_contract.txt")
    
    print("\n🎉 Agent demonstration completed!")

if __name__ == "__main__":
    main()
