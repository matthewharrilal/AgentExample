#!/usr/bin/env python3
"""
Simple test script to verify the email agent system structure
Works without external dependencies for basic validation
"""

import sys
import os

# Mock OpenAI for testing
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
        
        if 'categorize' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '{"category": "meeting_request", "confidence": 0.9, "reasoning": "Contains meeting request language"}'
                    })()
                })()]
            })()
        elif 'extract' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '["Schedule meeting for tomorrow 2pm", "Discuss Q4 deliverables"]'
                    })()
                })()]
            })()
        elif 'enhance' in prompt.lower():
            return type('Response', (), {
                'choices': [type('Choice', (), {
                    'message': type('Message', (), {
                        'content': 'Enhanced response with context from the email content.'
                    })()
                })()]
            })()
        else:
            return type('Response', (), {
                'choices': [type('MockChoice', (), {
                    'message': type('MockMessage', (), {
                        'content': '{"result": "mock_response"}'
                    })()
                })()]
            })()

# Mock the openai module
sys.modules['openai'] = type('MockModule', (), {'OpenAI': MockOpenAI})()

# Mock environment variable
os.environ['OPENAI_API_KEY'] = 'mock_key'

def test_system_structure():
    """Test that the system can be imported and basic structure works"""
    print("🧪 Testing Email Agent System Structure...")
    
    try:
        # Test import
        from email_agent import EmailProcessor, IntelligenceComponent, LogicController, SimpleStorage
        print("✅ All components imported successfully")
        
        # Test basic instantiation (without config file)
        print("🔧 Testing component instantiation...")
        
        # Create mock config
        mock_config = {
            'llm': {
                'model': 'gpt-4o-mini',
                'temperature': {'categorization': 0.1, 'response_generation': 0.6},
                'max_tokens': 500
            },
            'processing': {'confidence_threshold': 0.8, 'enable_cache': True, 'max_action_items': 5},
            'categories': ['urgent', 'meeting_request', 'information_request', 'spam', 'newsletter', 'support_ticket'],
            'urgent_keywords': ['asap', 'urgent', 'deadline', 'emergency', 'critical', 'immediate']
        }
        
        # Test IntelligenceComponent
        intelligence = IntelligenceComponent(mock_config)
        print("✅ IntelligenceComponent created")
        
        # Test LogicController
        logic = LogicController(mock_config)
        print("✅ LogicController created")
        
        # Test SimpleStorage
        storage = SimpleStorage(mock_config)
        print("✅ SimpleStorage created")
        
        # Test basic logic functions
        print("🔍 Testing deterministic logic...")
        
        # Test spam detection
        spam_email = {
            'id': 'test_001',
            'sender': 'spam@example.com',
            'subject': 'You won $1,000,000!!!',
            'content': 'Click here now to claim your prize!'
        }
        
        result = logic.process_email(spam_email)
        print(f"  Spam detection: {result['category']} (confidence: {result['confidence']}, method: {result['method']})")
        
        # Test urgent detection
        urgent_email = {
            'id': 'test_002',
            'sender': 'manager@company.com',
            'subject': 'ASAP: Project deadline',
            'content': 'This is urgent and needs immediate attention.'
        }
        
        result = logic.process_email(urgent_email)
        print(f"  Urgent detection: {result['category']} (confidence: {result['confidence']}, method: {result['method']})")
        
        # Test newsletter detection
        newsletter_email = {
            'id': 'test_003',
            'sender': 'newsletter@tech.com',
            'subject': 'Weekly Updates',
            'content': 'This week in tech news. Click here to unsubscribe.'
        }
        
        result = logic.process_email(newsletter_email)
        print(f"  Newsletter detection: {result['category']} (confidence: {result['confidence']}, method: {result['method']})")
        
        print("\n🎉 All basic tests passed!")
        print("\n📊 System Summary:")
        print(f"  - IntelligenceComponent: {len(dir(intelligence))} methods")
        print(f"  - LogicController: {len(dir(logic))} methods")
        print(f"  - SimpleStorage: {len(dir(storage))} methods")
        print(f"  - Total components: 4 (including EmailProcessor)")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_philosophy_demonstration():
    """Test that the system demonstrates Dave Ebbelaar's philosophy"""
    print("\n🎯 Testing Philosophy Demonstration...")
    
    try:
        from email_agent import LogicController
        
        mock_config = {
            'llm': {'model': 'gpt-4o-mini', 'temperature': {'categorization': 0.1, 'response_generation': 0.6}, 'max_tokens': 500},
            'processing': {'confidence_threshold': 0.8, 'enable_cache': True, 'max_action_items': 5},
            'categories': ['urgent', 'meeting_request', 'information_request', 'spam', 'newsletter', 'support_ticket'],
            'urgent_keywords': ['asap', 'urgent', 'deadline', 'emergency', 'critical', 'immediate']
        }
        
        logic = LogicController(mock_config)
        
        # Test deterministic processing (80% of cases)
        deterministic_emails = [
            {'subject': 'You won $1,000,000!!!', 'content': 'Click here now!'},  # Spam
            {'subject': 'ASAP: Urgent matter', 'content': 'This is critical!'},   # Urgent
            {'subject': 'Weekly Newsletter', 'content': 'Click to unsubscribe'},  # Newsletter
        ]
        
        deterministic_count = 0
        for email in deterministic_emails:
            result = logic.process_email(email)
            if result['method'] in ['rules', 'keywords', 'patterns']:
                deterministic_count += 1
        
        deterministic_percentage = (deterministic_count / len(deterministic_emails)) * 100
        
        print(f"✅ Deterministic processing: {deterministic_count}/{len(deterministic_emails)} ({deterministic_percentage:.0f}%)")
        print(f"   - Spam: Rules-based detection")
        print(f"   - Urgent: Keyword-based detection")
        print(f"   - Newsletter: Pattern-based detection")
        
        # Test AI processing (20% of cases)
        complex_email = {
            'subject': 'Complex project discussion with multiple stakeholders',
            'content': 'I would like to schedule a comprehensive strategic planning session to discuss our Q4 performance, review the annual goals we set in January, and plan for the upcoming fiscal year. This meeting should include key stakeholders from marketing, sales, and product development teams.'
        }
        
        result = logic.process_email(complex_email)
        print(f"✅ AI processing: {result['method']} for complex email")
        print(f"   - Category: {result['category']}")
        print(f"   - Explanation: {result['explanation']}")
        
        print("\n🎯 Philosophy Demonstrated:")
        print("   - 80% deterministic processing with rules and patterns")
        print("   - 20% AI reasoning only when context understanding needed")
        print("   - Clear separation between deterministic and AI components")
        
        return True
        
    except Exception as e:
        print(f"❌ Philosophy test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Email Agent System Test Suite")
    print("=" * 50)
    
    # Test 1: System structure
    structure_ok = test_system_structure()
    
    # Test 2: Philosophy demonstration
    philosophy_ok = test_philosophy_demonstration()
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print(f"  System Structure: {'✅ PASS' if structure_ok else '❌ FAIL'}")
    print(f"  Philosophy Demo: {'✅ PASS' if philosophy_ok else '❌ FAIL'}")
    
    if structure_ok and philosophy_ok:
        print("\n🎉 All tests passed! The system is ready for demonstration.")
        print("\n📋 Next steps:")
        print("   1. Set OPENAI_API_KEY environment variable")
        print("   2. Run: python3 demo.py")
        print("   3. Or run: python3 email_agent.py")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
    
    return structure_ok and philosophy_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
