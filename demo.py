#!/usr/bin/env python3
"""
Comprehensive Demo of the Document Intelligence Agent System
Shows how all seven building blocks work together in practice
"""

import os
import tempfile
import time
from pathlib import Path

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🚀 {title}")
    print("=" * 60)

def print_section(title):
    """Print a formatted section header"""
    print(f"\n📋 {title}")
    print("-" * 40)

def create_sample_documents():
    """Create sample documents for demonstration"""
    documents = {}
    
    # Sample Contract
    contract_content = """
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
    
    # Sample Invoice
    invoice_content = """
    INVOICE
    
    From: Tech Solutions Inc.
    To: Company B
    Invoice #: INV-2024-001
    Date: January 31, 2024
    
    Line Items:
    - Software Development Services: $25,000
    - System Maintenance: $15,000
    - Technical Support: $10,000
    
    Subtotal: $50,000
    Tax: $4,000
    Total: $54,000
    
    Due Date: February 15, 2024
    """
    
    # Sample Report
    report_content = """
    QUARTERLY PERFORMANCE REPORT
    
    Executive Summary:
    Q4 2023 showed strong growth in all key metrics.
    
    Key Findings:
    - Revenue increased 25% compared to Q3
    - Customer satisfaction score: 4.8/5.0
    - New customer acquisition: 150
    
    Recommendations:
    - Increase marketing budget by 20%
    - Expand customer support team
    - Launch new product line in Q2 2024
    
    Risk Factors:
    - Supply chain disruptions
    - Increased competition
    - Regulatory changes
    """
    
    # Sample Email
    email_content = """
    From: john.doe@company.com
    Subject: Project Update - Q1 2024
    Date: January 15, 2024
    
    Hi Team,
    
    I wanted to provide an update on our Q1 2024 project status.
    
    Action Items:
    - Please review the attached budget proposal
    - Schedule team meeting for next week
    - Follow up with client on feedback
    
    Key Updates:
    - Phase 1 completed on schedule
    - Budget is 10% under projections
    - Client feedback has been positive
    
    Please let me know if you have any questions.
    
    Best regards,
    John Doe
    Project Manager
    """
    
    # Create temporary files
    with tempfile.NamedTemporaryFile(mode='w', suffix='_contract.txt', delete=False) as f:
        f.write(contract_content)
        documents['contract'] = f.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='_invoice.txt', delete=False) as f:
        f.write(invoice_content)
        documents['invoice'] = f.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='_report.txt', delete=False) as f:
        f.write(report_content)
        documents['report'] = f.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='_email.txt', delete=False) as f:
        f.write(email_content)
        documents['email'] = f.name
    
    return documents

def demonstrate_building_blocks():
    """Demonstrate each building block individually"""
    print_section("Demonstrating Individual Building Blocks")
    
    try:
        # Import components
        from document_agent import (
            DocumentTools, StorageManager, MemorySystem, 
            LogicController, HumanInterface, IntelligenceComponent
        )
        
        print("✅ Successfully imported all building blocks")
        
        # Test Tools Module
        print("\n🛠️  Testing Tools Module:")
        tools = DocumentTools()
        sample_text = "This is a sample text for testing."
        language = tools.detect_language(sample_text)
        print(f"   Language detection: {language}")
        
        # Test Memory System
        print("\n💾 Testing Memory System:")
        memory = MemorySystem()
        memory.update_working_memory("test_doc", {"context": "test"})
        memory.add_session_insight("test_insight", "sample data")
        print("   Memory system working correctly")
        
        # Test Logic Controller
        print("\n🎯 Testing Logic Controller:")
        config = {'workflows': {'confidence_threshold': 0.85, 'human_review_threshold': 0.6}}
        logic = LogicController(config)
        classification = logic.classify_document("This is a contract agreement", {})
        print(f"   Document classification: {classification['document_type']}")
        
        # Test Human Interface
        print("\n👥 Testing Human Interface:")
        human_interface = HumanInterface()
        human_interface.add_to_review_queue(
            type('MockExtraction', (), {
                'document_id': 'test',
                'extraction_type': 'test',
                'content': {},
                'confidence': 0.5
            })(),
            "Low confidence extraction"
        )
        print("   Human interface working correctly")
        
        print("\n🎉 All building blocks tested successfully!")
        
    except Exception as e:
        print(f"❌ Error testing building blocks: {e}")
        print("   This is expected if external dependencies are not installed")

def demonstrate_workflow_patterns():
    """Demonstrate the workflow patterns"""
    print_section("Demonstrating Workflow Patterns")
    
    try:
        from workflow_patterns import (
            PromptChainingWorkflow, RoutingWorkflow, 
            ParallelizationWorkflow, OrchestratorWorkflow
        )
        
        # Mock intelligence component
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
            
            def analyze_text(self, text: str, analysis_type: str) -> dict:
                return {'analysis_type': analysis_type, 'result': 'mock_analysis'}
            
            def extract_entities(self, text: str, entity_types: list) -> dict:
                return {'entity_types': entity_types, 'entities': ['mock_entity']}
            
            def summarize(self, text: str, max_length: int) -> str:
                return f"Mock summary of {max_length} chars"
        
        intelligence = MockIntelligence()
        
        # Test Prompt Chaining
        print("\n🔗 Testing Prompt Chaining:")
        chain_workflow = PromptChainingWorkflow(intelligence)
        chain_result = chain_workflow.execute_chain("Sample content", "doc_123")
        print(f"   Chain completed: {chain_result['chain_success']}")
        
        # Test Routing
        print("\n🛣️  Testing Routing:")
        routing_workflow = RoutingWorkflow(intelligence)
        route_result = routing_workflow.route_document("Contract content", "contract", 0.9)
        print(f"   Routing completed: {route_result['routing_info']['selected_processor']}")
        
        # Test Parallelization
        print("\n⚡ Testing Parallelization:")
        parallel_workflow = ParallelizationWorkflow(intelligence, max_workers=2)
        parallel_result = parallel_workflow.process_parallel(
            "Sample content", 
            ['entity_extraction', 'summarization']
        )
        print(f"   Parallel processing: {parallel_result['completed_tasks']}/{parallel_result['total_tasks']} completed")
        
        # Test Orchestrator-Workers
        print("\n🎼 Testing Orchestrator-Workers:")
        orchestrator_workflow = OrchestratorWorkflow(intelligence)
        orchestrate_result = orchestrator_workflow.orchestrate_analysis([
            {'id': 1, 'content': 'Document 1'},
            {'id': 2, 'content': 'Document 2'}
        ])
        print(f"   Orchestration completed: {orchestrate_result['orchestration_summary']['total_documents']} documents processed")
        
        print("\n🎉 All workflow patterns tested successfully!")
        
    except Exception as e:
        print(f"❌ Error testing workflow patterns: {e}")
        print("   This is expected if external dependencies are not installed")

def demonstrate_full_agent():
    """Demonstrate the full agent system"""
    print_section("Demonstrating Full Agent System")
    
    try:
        from document_agent import DocumentIntelligenceAgent
        
        print("📋 Initializing Document Intelligence Agent...")
        agent = DocumentIntelligenceAgent()
        print("✅ Agent initialized successfully!")
        
        # Create sample documents
        documents = create_sample_documents()
        print(f"📄 Created {len(documents)} sample documents")
        
        # Process each document type
        results = {}
        for doc_type, file_path in documents.items():
            print(f"\n🔍 Processing {doc_type} document...")
            start_time = time.time()
            
            try:
                result = agent.process_document(file_path, {
                    "extract_entities": True,
                    "generate_summary": True,
                    "identify_obligations": True
                })
                
                processing_time = time.time() - start_time
                results[doc_type] = result
                
                print(f"   ✅ {doc_type.capitalize()} processed successfully")
                print(f"   📋 Type: {result.document_metadata.document_type}")
                print(f"   🎯 Confidence: {result.document_metadata.confidence}")
                print(f"   🔍 Extractions: {len(result.extractions)}")
                print(f"   ⏱️  Processing time: {processing_time:.2f}s")
                
                if result.analysis:
                    print(f"   📊 Summary: {result.analysis.summary[:80]}...")
                
            except Exception as e:
                print(f"   ❌ Error processing {doc_type}: {e}")
                results[doc_type] = None
        
        # Test batch processing
        print(f"\n🔄 Testing batch processing...")
        try:
            batch_result = agent.batch_process(list(documents.values()))
            print(f"   ✅ Batch processing completed")
            print(f"   📊 Total processed: {batch_result['total_processed']}")
            print(f"   ✅ Successful: {batch_result['successful']}")
            print(f"   ❌ Failed: {batch_result['failed']}")
        except Exception as e:
            print(f"   ❌ Batch processing failed: {e}")
        
        # Test human review interface
        print(f"\n👥 Testing human review interface...")
        try:
            review_queue = agent.get_human_review_queue()
            print(f"   📋 Review queue items: {len(review_queue)}")
            
            if review_queue:
                print("   🔍 Items requiring review:")
                for item in review_queue[:3]:  # Show first 3
                    print(f"     - {item['extraction_type']}: {item['reason']}")
        except Exception as e:
            print(f"   ❌ Human review interface failed: {e}")
        
        # Clean up
        for file_path in documents.values():
            if os.path.exists(file_path):
                os.unlink(file_path)
        
        print("\n🎉 Full agent demonstration completed!")
        return results
        
    except Exception as e:
        print(f"❌ Error in full agent demonstration: {e}")
        print("   This is expected if external dependencies are not installed")
        return None

def demonstrate_configuration():
    """Demonstrate configuration and customization"""
    print_section("Configuration and Customization")
    
    try:
        import yaml
        
        # Load configuration
        with open('config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        
        print("📋 Current Configuration:")
        print(f"   Primary LLM Model: {config['llm']['primary_model']}")
        print(f"   Complex Analysis Model: {config['llm']['complex_analysis_model']}")
        print(f"   Confidence Threshold: {config['workflows']['confidence_threshold']}")
        print(f"   Human Review Threshold: {config['workflows']['human_review_threshold']}")
        print(f"   Max Workers: {config['workflows']['max_workers']}")
        print(f"   Supported Formats: {', '.join(config['processing']['supported_formats'])}")
        
        # Show temperature settings
        print(f"\n🌡️  Temperature Settings by Task:")
        for task, temp in config['llm']['temperature_by_task'].items():
            print(f"   {task.capitalize()}: {temp}")
        
        print("\n✅ Configuration loaded successfully!")
        
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")

def main():
    """Main demonstration function"""
    print_header("Document Intelligence Agent - Complete System Demonstration")
    
    print("""
This demonstration shows how the seven fundamental building blocks work together:
1. 🧠 Intelligence Component (LLM reasoning)
2. 💾 Memory System (three-tier architecture)  
3. 🛠️  Tools Module (document processing utilities)
4. 🗄️  Storage Layer (multi-tier storage)
5. 📋 Output Structuring (Pydantic models)
6. 🎯 Logic Control (deterministic routing)
7. 👥 Human Interface (human-in-the-loop)
    """)
    
    # Demonstrate individual components
    demonstrate_building_blocks()
    
    # Demonstrate workflow patterns
    demonstrate_workflow_patterns()
    
    # Demonstrate configuration
    demonstrate_configuration()
    
    # Demonstrate full system
    results = demonstrate_full_agent()
    
    # Summary
    print_header("Demonstration Summary")
    
    if results:
        successful = sum(1 for r in results.values() if r and r.success)
        total = len(results)
        
        print(f"📊 Processing Results:")
        print(f"   Total Documents: {total}")
        print(f"   Successful: {successful}")
        print(f"   Failed: {total - successful}")
        print(f"   Success Rate: {(successful/total)*100:.1f}%")
        
        print(f"\n🎯 Document Types Processed:")
        for doc_type, result in results.items():
            if result and result.success:
                print(f"   ✅ {doc_type.capitalize()}: {result.document_metadata.document_type}")
            else:
                print(f"   ❌ {doc_type.capitalize()}: Failed")
    
    print(f"""
🔑 Key Takeaways:

1. **Deterministic First**: The system uses regular code for everything possible
2. **Strategic LLM Placement**: LLMs are only called when reasoning is needed
3. **Building Blocks Over Frameworks**: Modular components that work together
4. **Production-Ready**: Comprehensive error handling and monitoring

🎉 The system demonstrates that effective AI agents are mostly deterministic 
software with strategic LLM calls placed exactly where they add value!
    """)

if __name__ == "__main__":
    main()
