"""
Workflow Patterns Demonstration
Shows how the different workflow patterns work together in the agent system
"""

from typing import List, Dict, Any
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

# ============================================================================
# PROMPT CHAINING PATTERN
# ============================================================================

class PromptChainingWorkflow:
    """
    Implements a 4-step chain for document analysis:
    1. Classification: Identify document type and structure
    2. Extraction: Pull out relevant information
    3. Validation: Verify extracted data consistency
    4. Enrichment: Add context and insights
    """
    
    def __init__(self, intelligence_component):
        self.intelligence = intelligence_component
        self.checkpoints = {}
    
    def execute_chain(self, document_content: str, doc_id: str) -> Dict[str, Any]:
        """Execute the complete analysis chain"""
        print(f"🔗 Starting prompt chain for document {doc_id}")
        
        # Step 1: Classification
        print("   📋 Step 1: Document Classification")
        classification = self.intelligence.analyze_text(document_content, 'classification')
        self.checkpoints[doc_id] = {'classification': classification}
        
        # Step 2: Extraction
        print("   🔍 Step 2: Information Extraction")
        extraction = self.intelligence.analyze_text(document_content, 'extraction')
        self.checkpoints[doc_id]['extraction'] = extraction
        
        # Step 3: Validation
        print("   ✅ Step 3: Data Validation")
        validation = self._validate_extractions(extraction, classification)
        self.checkpoints[doc_id]['validation'] = validation
        
        # Step 4: Enrichment
        print("   🚀 Step 4: Context Enrichment")
        enrichment = self._enrich_with_context(extraction, validation, document_content)
        self.checkpoints[doc_id]['enrichment'] = enrichment
        
        print(f"   🎉 Chain completed for {doc_id}")
        
        return {
            'classification': classification,
            'extraction': extraction,
            'validation': validation,
            'enrichment': enrichment,
            'chain_success': True
        }
    
    def _validate_extractions(self, extraction: Dict, classification: Dict) -> Dict[str, Any]:
        """Validate extracted data for consistency"""
        # Simple validation logic (in production, more sophisticated)
        validation_result = {
            'is_consistent': True,
            'issues': [],
            'confidence': 0.8
        }
        
        # Check if extraction matches classification expectations
        if 'document_type' in classification:
            expected_fields = self._get_expected_fields(classification['document_type'])
            extracted_fields = list(extraction.keys())
            
            missing_fields = [field for field in expected_fields if field not in extracted_fields]
            if missing_fields:
                validation_result['issues'].append(f"Missing expected fields: {missing_fields}")
                validation_result['confidence'] -= 0.2
        
        return validation_result
    
    def _enrich_with_context(self, extraction: Dict, validation: Dict, content: str) -> Dict[str, Any]:
        """Add context and insights to extracted data"""
        # Use LLM to add context
        context_prompt = f"""
        Based on this extracted information and validation results, provide additional context:
        
        Extractions: {extraction}
        Validation: {validation}
        Content: {content[:1000]}...
        
        Return insights about:
        - Business implications
        - Risk factors
        - Action items
        - Related considerations
        """
        
        try:
            response = self.intelligence.client.chat.completions.create(
                model=self.intelligence.config['llm']['primary_model'],
                messages=[{"role": "user", "content": context_prompt}],
                temperature=0.3,
                max_tokens=500
            )
            
            return {
                'insights': response.choices[0].message.content,
                'enrichment_type': 'context_analysis',
                'confidence': 0.7
            }
        except Exception as e:
            return {
                'insights': f"Enrichment failed: {str(e)}",
                'enrichment_type': 'error',
                'confidence': 0.0
            }
    
    def _get_expected_fields(self, doc_type: str) -> List[str]:
        """Get expected fields for document type"""
        field_mapping = {
            'contract': ['parties', 'terms', 'dates', 'obligations'],
            'invoice': ['vendor', 'amount', 'line_items', 'due_date'],
            'report': ['summary', 'findings', 'recommendations'],
            'email': ['sender', 'subject', 'action_items', 'sentiment']
        }
        return field_mapping.get(doc_type, [])

# ============================================================================
# ROUTING PATTERN
# ============================================================================

class RoutingWorkflow:
    """
    Creates specialized processors for different document types:
    - ContractProcessor (legal terms, obligations, dates)
    - InvoiceProcessor (line items, totals, tax calculations)
    - ReportProcessor (key findings, metrics, recommendations)
    - EmailProcessor (intent, action items, sentiment)
    """
    
    def __init__(self, intelligence_component):
        self.intelligence = intelligence_component
        self.processors = {
            'contract': ContractProcessor(intelligence_component),
            'invoice': InvoiceProcessor(intelligence_component),
            'report': ReportProcessor(intelligence_component),
            'email': EmailProcessor(intelligence_component),
            'general': GeneralProcessor(intelligence_component)
        }
    
    def route_document(self, content: str, doc_type: str, confidence: float) -> Dict[str, Any]:
        """Route document to appropriate processor"""
        print(f"🛣️  Routing document type: {doc_type} (confidence: {confidence})")
        
        # Multi-level routing
        if confidence < 0.7:
            print("   ⚠️  Low confidence - using general processor")
            processor = self.processors['general']
        elif doc_type in self.processors:
            processor = self.processors[doc_type]
        else:
            print("   ❓ Unknown type - using general processor")
            processor = self.processors['general']
        
        # Execute processing
        result = processor.process(content)
        result['routing_info'] = {
            'selected_processor': processor.__class__.__name__,
            'routing_confidence': confidence,
            'routing_reason': f"Type: {doc_type}, Confidence: {confidence}"
        }
        
        return result

class BaseProcessor:
    """Base class for all document processors"""
    
    def __init__(self, intelligence_component):
        self.intelligence = intelligence_component
    
    def process(self, content: str) -> Dict[str, Any]:
        """Base processing method"""
        raise NotImplementedError

class ContractProcessor(BaseProcessor):
    """Specialized processor for contracts"""
    
    def process(self, content: str) -> Dict[str, Any]:
        print("   📜 Processing as contract")
        
        # Extract legal entities
        parties = self.intelligence.extract_entities(content, ['people', 'organizations'])
        
        # Extract dates
        dates = self.intelligence.extract_entities(content, ['dates'])
        
        # Extract obligations
        obligations = self.intelligence.analyze_text(content, 'extraction')
        
        return {
            'processor_type': 'contract',
            'parties': parties,
            'dates': dates,
            'obligations': obligations,
            'processing_time': datetime.now().isoformat()
        }

class InvoiceProcessor(BaseProcessor):
    """Specialized processor for invoices"""
    
    def process(self, content: str) -> Dict[str, Any]:
        print("   💰 Processing as invoice")
        
        # Extract vendor information
        vendor = self.intelligence.extract_entities(content, ['organizations'])
        
        # Extract amounts (using regex for deterministic extraction)
        import re
        amounts = re.findall(r'\$[\d,]+\.?\d*', content)
        
        # Extract line items
        line_items = self._extract_line_items(content)
        
        return {
            'processor_type': 'invoice',
            'vendor': vendor,
            'amounts': amounts,
            'line_items': line_items,
            'processing_time': datetime.now().isoformat()
        }
    
    def _extract_line_items(self, content: str) -> List[Dict[str, Any]]:
        """Extract line items from invoice content"""
        # Simple extraction logic
        lines = content.split('\n')
        items = []
        
        for line in lines:
            if '$' in line and any(word in line.lower() for word in ['service', 'item', 'product']):
                items.append({
                    'description': line.strip(),
                    'amount': re.findall(r'\$[\d,]+\.?\d*', line)[0] if re.findall(r'\$[\d,]+\.?\d*', line) else None
                })
        
        return items

class ReportProcessor(BaseProcessor):
    """Specialized processor for reports"""
    
    def process(self, content: str) -> Dict[str, Any]:
        print("   📊 Processing as report")
        
        # Generate summary
        summary = self.intelligence.summarize(content, 300)
        
        # Extract key findings
        findings = self.intelligence.analyze_text(content, 'extraction')
        
        # Extract recommendations
        recommendations = self._extract_recommendations(content)
        
        return {
            'processor_type': 'report',
            'summary': summary,
            'findings': findings,
            'recommendations': recommendations,
            'processing_time': datetime.now().isoformat()
        }
    
    def _extract_recommendations(self, content: str) -> List[str]:
        """Extract recommendations from report content"""
        # Look for recommendation patterns
        lines = content.split('\n')
        recommendations = []
        
        for line in lines:
            line_lower = line.lower()
            if any(word in line_lower for word in ['recommend', 'suggest', 'should', 'must']):
                recommendations.append(line.strip())
        
        return recommendations

class EmailProcessor(BaseProcessor):
    """Specialized processor for emails"""
    
    def process(self, content: str) -> Dict[str, Any]:
        print("   📧 Processing as email")
        
        # Extract sender and subject
        sender = self._extract_sender(content)
        subject = self._extract_subject(content)
        
        # Extract action items
        action_items = self._extract_action_items(content)
        
        # Analyze sentiment
        sentiment = self.intelligence.analyze_text(content, 'sentiment')
        
        return {
            'processor_type': 'email',
            'sender': sender,
            'subject': subject,
            'action_items': action_items,
            'sentiment': sentiment,
            'processing_time': datetime.now().isoformat()
        }
    
    def _extract_sender(self, content: str) -> str:
        """Extract sender information"""
        lines = content.split('\n')
        for line in lines:
            if line.lower().startswith('from:'):
                return line.replace('From:', '').strip()
        return "Unknown"
    
    def _extract_subject(self, content: str) -> str:
        """Extract subject information"""
        lines = content.split('\n')
        for line in lines:
            if line.lower().startswith('subject:'):
                return line.replace('Subject:', '').strip()
        return "No subject"
    
    def _extract_action_items(self, content: str) -> List[str]:
        """Extract action items from email"""
        lines = content.split('\n')
        action_items = []
        
        for line in lines:
            line_lower = line.lower()
            if any(word in line_lower for word in ['please', 'need', 'action', 'todo', 'follow up']):
                action_items.append(line.strip())
        
        return action_items

class GeneralProcessor(BaseProcessor):
    """Fallback processor for unknown document types"""
    
    def process(self, content: str) -> Dict[str, Any]:
        print("   🔍 Processing with general processor")
        
        # Basic extraction
        entities = self.intelligence.extract_entities(content, ['people', 'organizations', 'dates'])
        summary = self.intelligence.summarize(content, 200)
        
        return {
            'processor_type': 'general',
            'entities': entities,
            'summary': summary,
            'processing_time': datetime.now().isoformat()
        }

# ============================================================================
# PARALLELIZATION PATTERN
# ============================================================================

class ParallelizationWorkflow:
    """
    Implements concurrent processing for:
    - Multi-page document analysis
    - Multiple extraction types
    - Cross-validation checks
    - Language detection and translation
    """
    
    def __init__(self, intelligence_component, max_workers: int = 4):
        self.intelligence = intelligence_component
        self.max_workers = max_workers
    
    def process_parallel(self, content: str, tasks: List[str]) -> Dict[str, Any]:
        """Process multiple tasks in parallel"""
        print(f"⚡ Starting parallel processing with {len(tasks)} tasks")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_task = {
                executor.submit(self._execute_task, content, task): task 
                for task in tasks
            }
            
            # Collect results as they complete
            results = {}
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    result = future.result()
                    results[task] = result
                    print(f"   ✅ {task} completed")
                except Exception as e:
                    results[task] = {'error': str(e)}
                    print(f"   ❌ {task} failed: {e}")
        
        return {
            'parallel_results': results,
            'total_tasks': len(tasks),
            'completed_tasks': len([r for r in results.values() if 'error' not in r]),
            'processing_time': datetime.now().isoformat()
        }
    
    def _execute_task(self, content: str, task: str) -> Dict[str, Any]:
        """Execute a single processing task"""
        if task == 'entity_extraction':
            return self.intelligence.extract_entities(content, ['people', 'organizations', 'dates'])
        elif task == 'summarization':
            return {'summary': self.intelligence.summarize(content, 200)}
        elif task == 'classification':
            return self.intelligence.analyze_text(content, 'classification')
        elif task == 'sentiment_analysis':
            return self.intelligence.analyze_text(content, 'sentiment')
        else:
            return {'error': f'Unknown task: {task}'}

# ============================================================================
# ORCHESTRATOR-WORKERS PATTERN
# ============================================================================

class OrchestratorWorkflow:
    """
    For complex document sets requiring coordinated analysis:
    - Orchestrator analyzes document relationships
    - Assigns specialized tasks to worker processes
    - Workers handle specific extraction types
    - Results synthesis into comprehensive report
    """
    
    def __init__(self, intelligence_component):
        self.intelligence = intelligence_component
        self.workers = {
            'entity_worker': EntityWorker(intelligence_component),
            'temporal_worker': TemporalWorker(intelligence_component),
            'financial_worker': FinancialWorker(intelligence_component),
            'legal_worker': LegalWorker(intelligence_component)
        }
    
    def orchestrate_analysis(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Orchestrate analysis across multiple documents"""
        print(f"🎼 Orchestrating analysis for {len(documents)} documents")
        
        # Analyze document relationships
        relationships = self._analyze_relationships(documents)
        print(f"   🔗 Found {len(relationships)} document relationships")
        
        # Assign tasks to workers
        worker_tasks = self._assign_worker_tasks(documents, relationships)
        
        # Execute worker tasks
        worker_results = {}
        for worker_name, tasks in worker_tasks.items():
            if worker_name in self.workers:
                print(f"   👷 {worker_name} processing {len(tasks)} tasks")
                worker_results[worker_name] = self.workers[worker_name].process_tasks(tasks)
        
        # Synthesize results
        synthesis = self._synthesize_results(worker_results, relationships)
        
        return {
            'orchestration_summary': {
                'total_documents': len(documents),
                'relationships_found': len(relationships),
                'workers_used': list(worker_results.keys()),
                'total_tasks': sum(len(tasks) for tasks in worker_tasks.values())
            },
            'worker_results': worker_results,
            'relationships': relationships,
            'synthesis': synthesis
        }
    
    def _analyze_relationships(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze relationships between documents"""
        relationships = []
        
        # Simple relationship detection (in production, more sophisticated)
        for i, doc1 in enumerate(documents):
            for j, doc2 in enumerate(documents[i+1:], i+1):
                # Check for common entities
                if self._has_common_entities(doc1, doc2):
                    relationships.append({
                        'doc1_id': i,
                        'doc2_id': j,
                        'relationship_type': 'entity_overlap',
                        'strength': 0.8
                    })
                
                # Check for temporal relationships
                if self._has_temporal_relationship(doc1, doc2):
                    relationships.append({
                        'doc1_id': i,
                        'doc2_id': j,
                        'relationship_type': 'temporal',
                        'strength': 0.6
                    })
        
        return relationships
    
    def _has_common_entities(self, doc1: Dict, doc2: Dict) -> bool:
        """Check if documents have common entities"""
        # Simplified check
        return True  # In production, actual entity comparison
    
    def _has_temporal_relationship(self, doc1: Dict, doc2: Dict) -> bool:
        """Check if documents have temporal relationship"""
        # Simplified check
        return True  # In production, actual date comparison
    
    def _assign_worker_tasks(self, documents: List[Dict], relationships: List[Dict]) -> Dict[str, List]:
        """Assign tasks to appropriate workers"""
        worker_tasks = {
            'entity_worker': [],
            'temporal_worker': [],
            'financial_worker': [],
            'legal_worker': []
        }
        
        # Simple task assignment (in production, more sophisticated)
        for doc in documents:
            worker_tasks['entity_worker'].append({
                'task_type': 'extract_entities',
                'document': doc,
                'priority': 'high'
            })
            
            if 'financial' in str(doc).lower():
                worker_tasks['financial_worker'].append({
                    'task_type': 'extract_financial_data',
                    'document': doc,
                    'priority': 'high'
                })
        
        return worker_tasks
    
    def _synthesize_results(self, worker_results: Dict, relationships: List[Dict]) -> Dict[str, Any]:
        """Synthesize worker results into comprehensive report"""
        synthesis = {
            'cross_document_insights': [],
            'relationship_analysis': relationships,
            'consolidated_entities': {},
            'timeline_analysis': {},
            'risk_assessment': {}
        }
        
        # In production, this would be more sophisticated
        synthesis['summary'] = f"Synthesized results from {len(worker_results)} workers"
        
        return synthesis

# Worker classes
class BaseWorker:
    """Base worker class"""
    
    def __init__(self, intelligence_component):
        self.intelligence = intelligence_component
    
    def process_tasks(self, tasks: List[Dict]) -> Dict[str, Any]:
        """Process a list of tasks"""
        results = []
        for task in tasks:
            try:
                result = self._process_single_task(task)
                results.append(result)
            except Exception as e:
                results.append({'error': str(e), 'task': task})
        
        return {
            'worker_type': self.__class__.__name__,
            'tasks_processed': len(tasks),
            'successful_tasks': len([r for r in results if 'error' not in r]),
            'results': results
        }
    
    def _process_single_task(self, task: Dict) -> Dict[str, Any]:
        """Process a single task"""
        raise NotImplementedError

class EntityWorker(BaseWorker):
    """Worker for entity extraction tasks"""
    
    def _process_single_task(self, task: Dict) -> Dict[str, Any]:
        content = str(task['document'])
        return {
            'task_id': task.get('task_type'),
            'entities': self.intelligence.extract_entities(content, ['people', 'organizations']),
            'processing_time': datetime.now().isoformat()
        }

class TemporalWorker(BaseWorker):
    """Worker for temporal analysis tasks"""
    
    def _process_single_task(self, task: Dict) -> Dict[str, Any]:
        content = str(task['document'])
        return {
            'task_id': task.get('task_type'),
            'temporal_data': self.intelligence.extract_entities(content, ['dates']),
            'processing_time': datetime.now().isoformat()
        }

class FinancialWorker(BaseWorker):
    """Worker for financial data extraction"""
    
    def _process_single_task(self, task: Dict) -> Dict[str, Any]:
        content = str(task['document'])
        # Extract financial amounts
        import re
        amounts = re.findall(r'\$[\d,]+\.?\d*', content)
        return {
            'task_id': task.get('task_type'),
            'financial_data': {'amounts': amounts},
            'processing_time': datetime.now().isoformat()
        }

class LegalWorker(BaseWorker):
    """Worker for legal document analysis"""
    
    def _process_single_task(self, task: Dict) -> Dict[str, Any]:
        content = str(task['document'])
        return {
            'task_id': task.get('task_type'),
            'legal_analysis': self.intelligence.analyze_text(content, 'extraction'),
            'processing_time': datetime.now().isoformat()
        }

# ============================================================================
# DEMONSTRATION
# ============================================================================

def demonstrate_workflows():
    """Demonstrate all workflow patterns"""
    print("🎭 Workflow Patterns Demonstration")
    print("=" * 50)
    
    # Mock intelligence component for demonstration
    class MockIntelligence:
        def __init__(self):
            self.config = {'llm': {'primary_model': 'gpt-4o-mini'}}
            
            # Create mock response
            mock_message = type('MockMessage', (), {'content': '{"result": "mock_response"}'})()
            mock_choice = type('MockChoice', (), {'message': mock_message})()
            mock_response = type('MockResponse', (), {'choices': [mock_choice]})()
            
            # Create mock client chain
            mock_completions = type('MockCompletions', (), {'create': lambda **kwargs: mock_response})()
            mock_chat = type('MockChat', (), {'completions': lambda: mock_completions})()
            self.client = type('MockClient', (), {'chat': lambda: mock_chat})()
        
        def analyze_text(self, text: str, analysis_type: str) -> Dict[str, Any]:
            return {'analysis_type': analysis_type, 'result': 'mock_analysis'}
        
        def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, Any]:
            return {'entity_types': entity_types, 'entities': ['mock_entity']}
        
        def summarize(self, text: str, max_length: int) -> str:
            return f"Mock summary of {max_length} chars"
    
    intelligence = MockIntelligence()
    
    # 1. Prompt Chaining
    print("\n🔗 1. Prompt Chaining Pattern")
    chain_workflow = PromptChainingWorkflow(intelligence)
    chain_result = chain_workflow.execute_chain("Sample document content", "doc_123")
    print(f"   Chain result: {chain_result['chain_success']}")
    
    # 2. Routing
    print("\n🛣️  2. Routing Pattern")
    routing_workflow = RoutingWorkflow(intelligence)
    route_result = routing_workflow.route_document("Contract content", "contract", 0.9)
    print(f"   Routing result: {route_result['routing_info']['selected_processor']}")
    
    # 3. Parallelization
    print("\n⚡ 3. Parallelization Pattern")
    parallel_workflow = ParallelizationWorkflow(intelligence, max_workers=2)
    parallel_result = parallel_workflow.process_parallel(
        "Sample content", 
        ['entity_extraction', 'summarization', 'classification']
    )
    print(f"   Parallel processing: {parallel_result['completed_tasks']}/{parallel_result['total_tasks']} completed")
    
    # 4. Orchestrator-Workers
    print("\n🎼 4. Orchestrator-Workers Pattern")
    orchestrator_workflow = OrchestratorWorkflow(intelligence)
    orchestrate_result = orchestrator_workflow.orchestrate_analysis([
        {'id': 1, 'content': 'Document 1'},
        {'id': 2, 'content': 'Document 2'}
    ])
    print(f"   Orchestration: {orchestrate_result['orchestration_summary']['total_documents']} documents processed")
    
    print("\n🎉 All workflow patterns demonstrated successfully!")
    print("\nThese patterns show how the agent system can:")
    print("- Chain multiple LLM calls for complex analysis")
    print("- Route documents to specialized processors")
    print("- Process multiple tasks in parallel")
    print("- Coordinate analysis across document sets")

if __name__ == "__main__":
    demonstrate_workflows()
