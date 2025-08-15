# Document Intelligence Agent

A production-ready AI agent system that demonstrates Dave Ebbelaar's philosophy: **"Most effective AI agents aren't actually that agentic at all - they're mostly deterministic software with strategic LLM calls placed exactly where they add value."**

## 🏗️ Architecture Overview

This system implements the **seven fundamental building blocks** of effective AI agents, working together to process documents intelligently while minimizing unnecessary LLM calls.

### The Seven Building Blocks

1. **🧠 Intelligence Component** (`IntelligenceComponent`)
   - **Purpose**: Core LLM reasoning - the ONLY place where actual "thinking" happens
   - **Strategy**: Strategic LLM calls for classification, extraction, and summarization
   - **Features**: Response caching, temperature control, model selection

2. **💾 Memory System** (`MemorySystem`)
   - **Three-tier architecture**:
     - Working Memory: Current document context
     - Session Memory: Cross-document insights
     - Persistent Memory: Historical patterns
   - **Future-ready**: Interface for multi-agent coordination

3. **🛠️ Tools Module** (`DocumentTools`)
   - **Deterministic operations**: PDF text extraction, metadata parsing, language detection
   - **No LLM calls**: Pure software for predictable, fast operations
   - **Stateless design**: Reusable across different document types

4. **🗄️ Storage Layer** (`StorageManager`)
   - **Multi-tier storage**: SQLite (metadata), file system (documents), ChromaDB (vectors)
   - **Fallback mechanisms**: Redis cache with in-memory fallback
   - **Scalable design**: Horizontal scaling potential

5. **📋 Output Structuring** (`Pydantic Models`)
   - **Structured data**: Type-safe models for all outputs
   - **Validation**: Automatic validation with detailed error messages
   - **Consistency**: Standardized format across all components

6. **🎯 Logic Control** (`LogicController`)
   - **Deterministic routing**: Rule-based document classification
   - **Pipeline selection**: Choose processing steps based on document type
   - **Quality gates**: Confidence thresholds and human review triggers

7. **👥 Human Interface** (`HumanInterface`)
   - **Human-in-the-loop**: Validation requests for low-confidence extractions
   - **Review queue**: Priority-based routing to human reviewers
   - **Feedback loop**: Learning from human corrections

## 🚀 How It Works

### Document Processing Flow

```
Document Input → Metadata Extraction → Classification → Pipeline Selection → Processing → Storage → Analysis → Output
     ↓              ↓                    ↓              ↓              ↓         ↓         ↓         ↓
  File System   DocumentTools      LogicController  Intelligence   Storage   Memory   LLM      Structured
                                                                   Manager   System   Calls    Results
```

### Key Design Principles

1. **Deterministic First**: Use regular code for everything possible
2. **Strategic LLM Placement**: Only call LLMs when reasoning with context is needed
3. **Building Blocks Over Frameworks**: Modular components that work together
4. **Production-Ready**: Error handling, logging, and monitoring from day one

## 📦 Installation

```bash
# Clone the repository
git clone <your-repo>
cd AgentExample

# Install dependencies
pip install -r requirements.txt

# Set your OpenAI API key
export OPENAI_API_KEY="your-api-key-here"
```

## 🔧 Configuration

The system uses `config.yaml` for all configuration:

```yaml
llm:
  primary_model: "gpt-4o-mini"      # Fast, cost-effective model
  complex_analysis_model: "gpt-4o"  # For complex reasoning tasks
  temperature_by_task:
    classification: 0.1              # Low temperature for consistent classification
    extraction: 0.3                  # Medium for balanced extraction
    creative: 0.7                    # Higher for creative tasks

workflows:
  confidence_threshold: 0.85         # Minimum confidence for auto-processing
  human_review_threshold: 0.6        # When to escalate to human review
  max_workers: 10                    # Parallel processing limit
```

## 💻 Usage Examples

### Basic Document Processing

```python
from document_agent import DocumentIntelligenceAgent

# Initialize the agent
agent = DocumentIntelligenceAgent()

# Process a single document
result = agent.process_document(
    file_path="contracts/service_agreement.pdf",
    options={
        "extract_entities": True,
        "generate_summary": True,
        "identify_obligations": True
    }
)

# Access results
print(f"Document type: {result.document_metadata.document_type}")
print(f"Confidence: {result.document_metadata.confidence}")
print(f"Extractions: {len(result.extractions)}")

for extraction in result.extractions:
    print(f"- {extraction.extraction_type}: {extraction.confidence}")
```

### Batch Processing

```python
# Process multiple documents
batch_result = agent.batch_process([
    "doc1.pdf",
    "doc2.pdf", 
    "doc3.pdf"
], options={"parallel": True})

# Monitor progress
status = agent.get_processing_status(batch_result['job_id'])
print(f"Processed: {status['completed']}/{status['total']}")
```

### Human Review Interface

```python
# Get items requiring human review
review_queue = agent.get_human_review_queue(priority='high')

for item in review_queue:
    print(f"Review needed: {item['extraction_type']}")
    print(f"Confidence: {item['confidence']}")
    print(f"Reason: {item['reason']}")

# Submit human feedback
agent.submit_human_feedback(
    extraction_id="ext_123",
    feedback={
        "reviewer": "john_doe",
        "correction": "Corrected entity name",
        "confidence": 0.95
    }
)
```

## 🔍 Understanding the Architecture

### Why This Design Works

1. **Minimal LLM Calls**: LLMs are only called for tasks requiring reasoning:
   - Document classification (when rules fail)
   - Entity extraction from complex text
   - Summarization and analysis
   - Action item identification

2. **Deterministic Operations**: Everything else uses regular software:
   - File parsing and metadata extraction
   - Database operations and storage
   - Pipeline routing and decision logic
   - Error handling and validation

3. **Strategic Intelligence**: LLMs handle the "thinking" parts:
   - Understanding document context
   - Extracting semantic meaning
   - Generating insights and summaries
   - Identifying patterns and relationships

### Workflow Patterns

The system implements several workflow patterns:

- **Prompt Chaining**: Sequential LLM calls for complex analysis
- **Routing**: Document-type-specific processing pipelines
- **Parallelization**: Concurrent processing of document sections
- **Orchestrator-Workers**: Coordinated multi-step analysis

## 🧪 Testing and Development

### Running the Demo

```bash
# Run the built-in demonstration
python document_agent.py
```

This will:
1. Initialize the agent system
2. Create a sample contract document
3. Process it through the complete pipeline
4. Display results and demonstrate human review capabilities

### Adding New Document Types

To add support for new document types:

1. **Extend Logic Controller**:
```python
def classify_document(self, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    # Add new classification rules
    if 'proposal' in content.lower():
        doc_type = 'proposal'
        confidence = 0.85
    # ... existing code
```

2. **Add Processing Pipeline**:
```python
def select_processing_pipeline(self, doc_type: str, confidence: float) -> List[str]:
    pipelines = {
        # ... existing pipelines
        'proposal': ['extract_client', 'extract_scope', 'extract_budget', 'validate_timeline']
    }
```

3. **Implement Extraction Methods**:
```python
def _extract_client(self, content: str) -> ExtractionResult:
    # Implementation for client extraction
    pass
```

## 📊 Production Features

### Monitoring and Observability

- **Comprehensive logging**: All operations are logged with structured data
- **Performance metrics**: Processing times, token usage, confidence scores
- **Error tracking**: Detailed error context and recovery strategies
- **Cost monitoring**: LLM API usage and cost tracking

### Error Handling

- **Graceful degradation**: Partial results on failure
- **Retry strategies**: Exponential backoff for transient failures
- **Circuit breakers**: Protection against external service failures
- **Dead letter queues**: Failed documents for later processing

### Scalability Considerations

- **Stateless components**: Easy horizontal scaling
- **Database indexing**: Optimized for quick retrieval
- **Caching strategies**: Multiple layers of caching
- **Async processing**: Non-blocking operations

## 🚀 Future Expansion

The system is designed with these future capabilities in mind:

1. **Multi-Agent Coordination**: Clean interfaces for agent communication
2. **Specialized Sub-Agents**: Domain-specific processing agents
3. **Learning Pipeline**: Continuous improvement from feedback
4. **Distributed Processing**: Horizontal scaling across multiple nodes
5. **Event-Driven Architecture**: Message passing for loose coupling

## 🎯 Success Metrics

- **Document processing accuracy**: > 95%
- **Average processing time**: < 30 seconds per document
- **LLM cost**: < $0.10 per document
- **Human review rate**: < 15%
- **System uptime**: > 99.9%
- **Cache hit rate**: > 60%

## 🔑 Key Takeaways

This implementation demonstrates that **effective AI agents are mostly deterministic software with strategic LLM calls placed exactly where they add value**. The system:

- Uses LLMs only for reasoning and understanding
- Handles everything else with regular, predictable code
- Maintains high performance through intelligent caching
- Provides human oversight for quality control
- Scales efficiently through modular design

The result is a production-ready system that's both intelligent and reliable, embodying the principle that AI should enhance software rather than replace it.
