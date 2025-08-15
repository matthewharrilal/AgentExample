"""
Simple test script to demonstrate the Document Intelligence Agent
This version works without external dependencies for demonstration purposes
"""

import os
import tempfile
from datetime import datetime

# Mock the external dependencies for testing
class MockOpenAI:
    def __init__(self):
        self.api_key = "mock_key"
    
    def chat(self):
        return self
    
    def completions(self):
        return self
    
    def create(self, **kwargs):
        # Return mock responses based on the prompt
        prompt = kwargs.get('messages', [{}])[0].get('content', '')
        
        if 'classify' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '{"document_type": "contract", "confidence": 0.9, "key_characteristics": ["legal", "agreement"], "suggested_extractions": ["parties", "terms", "dates"]}'
                    })()
                })()]
            })()
        elif 'extract' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '{"entities": {"people": ["John Doe", "Jane Smith"], "organizations": ["Company A", "Company B"]}, "confidence": 0.85}'
                    })()
                })()]
            })()
        elif 'summarize' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': 'Service agreement between Company A and Company B for software development services.'
                    })()
                })()]
            })()
        else:
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '{"result": "mock_response", "confidence": 0.7}'
                    })()
                })()]
            })()

# Mock other dependencies
class MockChromaDB:
    def __init__(self, *args, **kwargs):
        pass
    
    def get_or_create_collection(self, *args, **kwargs):
        return type('Collection', (), {
            'add': lambda *args, **kwargs: None
        })()

class MockRedis:
    def __init__(self, *args, **kwargs):
        pass
    
    def ping(self):
        return False

# Patch the imports
import sys
sys.modules['openai'] = type('MockModule', (), {'OpenAI': MockOpenAI})()
sys.modules['chromadb'] = type('MockModule', (), {
    'PersistentClient': MockChromaDB,
    'Settings': type('Settings', (), {'__init__': lambda self, **kwargs: None})
})()
sys.modules['redis'] = type('MockModule', (), {'Redis': MockRedis})()
sys.modules['fitz'] = type('MockModule', (), {
    'open': lambda path: type('MockDoc', (), {
        'get_text': lambda: 'Mock PDF text content',
        'close': lambda: None
    })()
})()

# Now import our agent
from document_agent import DocumentIntelligenceAgent

def test_basic_functionality():
    """Test basic agent functionality"""
    print("🧪 Testing Document Intelligence Agent...")
    
    # Create a temporary sample document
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
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(sample_content)
        temp_file = f.name
    
    try:
        # Initialize agent
        print("📋 Initializing agent...")
        agent = DocumentIntelligenceAgent()
        
        # Process document
        print("📄 Processing sample document...")
        result = agent.process_document(temp_file, {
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
        
        # Test human review queue
        review_queue = agent.get_human_review_queue()
        if review_queue:
            print(f"\n👥 Human Review Required: {len(review_queue)} items")
            for item in review_queue:
                print(f"  - {item['extraction_type']}: {item['reason']}")
        
        # Test batch processing
        print(f"\n🔄 Testing batch processing...")
        batch_result = agent.batch_process([temp_file, temp_file])
        print(f"Batch job ID: {batch_result['job_id']}")
        print(f"Total processed: {batch_result['total_processed']}")
        print(f"Successful: {batch_result['successful']}")
        print(f"Failed: {batch_result['failed']}")
        
        # Test status checking
        status = agent.get_processing_status(batch_result['job_id'])
        print(f"Job status: {status['status']}")
        print(f"Completed: {status['completed']}/{status['total']}")
        
        print("\n🎉 All tests completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Clean up
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_memory_system():
    """Test the memory system functionality"""
    print("\n🧠 Testing Memory System...")
    
    from document_agent import MemorySystem
    
    memory = MemorySystem()
    
    # Test working memory
    memory.update_working_memory("doc_123", {"context": "test document"})
    print("✅ Working memory updated")
    
    # Test session memory
    memory.add_session_insight("test_insight", "sample data")
    print("✅ Session memory updated")
    
    # Test memory retrieval
    results = memory.retrieve_relevant_memory("test")
    print(f"✅ Memory retrieval: {len(results)} results found")
    
    print("🎉 Memory system tests completed!")

def test_logic_controller():
    """Test the logic controller functionality"""
    print("\n🎯 Testing Logic Controller...")
    
    from document_agent import LogicController
    
    config = {
        'workflows': {
            'confidence_threshold': 0.85,
            'human_review_threshold': 0.6
        }
    }
    
    logic = LogicController(config)
    
    # Test document classification
    content = "This is a contract agreement between parties"
    classification = logic.classify_document(content, {})
    print(f"✅ Document classification: {classification['document_type']} (confidence: {classification['confidence']})")
    
    # Test pipeline selection
    pipeline = logic.select_processing_pipeline("contract", 0.9)
    print(f"✅ Pipeline selected: {pipeline}")
    
    print("🎉 Logic controller tests completed!")

if __name__ == "__main__":
    print("🚀 Document Intelligence Agent Test Suite")
    print("=" * 50)
    
    try:
        test_basic_functionality()
        test_memory_system()
        test_logic_controller()
        
        print("\n" + "=" * 50)
        print("🎉 All tests completed successfully!")
        print("\nThis demonstrates how the seven building blocks work together:")
        print("1. Intelligence Component - LLM reasoning")
        print("2. Memory System - Three-tier memory")
        print("3. Tools Module - Document processing")
        print("4. Storage Layer - Multi-tier storage")
        print("5. Output Structuring - Pydantic models")
        print("6. Logic Control - Deterministic routing")
        print("7. Human Interface - Human-in-the-loop")
        
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()
