"""
Smart Email Assistant - Beginner AI Agent Example
Demonstrating Dave Ebbelaar's philosophy: "Use regular code for everything possible, 
only call LLMs when reasoning with context is needed."

This example shows:
- 80% deterministic processing with rules and patterns
- 20% AI reasoning only where context understanding adds value
- Clear component separation for educational purposes
- Production-ready patterns in simplified form
"""

import os
import json
import time
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional
import openai
import yaml
from pathlib import Path

# ============================================================================
# 1. INTELLIGENCE COMPONENT (40-50 lines)
# ============================================================================

class IntelligenceComponent:
    """Simple LLM interface showing strategic AI placement and caching"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = openai.OpenAI()
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.client.api_key = api_key
        self.cache, self.cache_hits, self.cache_misses = {}, 0, 0
    
    def categorize_email(self, subject: str, content: str) -> Dict[str, Any]:
        """Use AI to categorize emails when rules are inconclusive"""
        cache_key = f"categorize_{hashlib.md5(f'{subject}{content}'.encode()).hexdigest()}"
        
        if cache_key in self.cache:
            self.cache_hits += 1
            return self.cache[cache_key]
        
        self.cache_misses += 1
        
        try:
            prompt = f"""Categorize this email into one of these categories: {', '.join(self.config['categories'])}
Subject: {subject}
Content: {content[:500]}...
Return JSON with: category, confidence (0.0-1.0), reasoning"""
            
            response = self.client.chat.completions.create(
                model=self.config['llm']['model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config['llm']['temperature']['categorization'],
                max_tokens=self.config['llm']['max_tokens']
            )
            
            result = json.loads(response.choices[0].message.content)
            self.cache[cache_key] = result
            return result
            
        except Exception as e:
            return {'category': 'unknown', 'confidence': 0.0, 'reasoning': f'AI failed: {str(e)}'}
    
    def extract_action_items(self, content: str) -> List[str]:
        """Use AI to extract action items from complex emails"""
        if len(content.split()) < 20:
            return []
        
        cache_key = f"actions_{hashlib.md5(content.encode()).hexdigest()}"
        
        if cache_key in self.cache:
            self.cache_hits += 1
            return self.cache[cache_key]
        
        self.cache_misses += 1
        
        try:
            prompt = f"""Extract specific action items from this email content. Return as JSON list.
Content: {content[:800]}...
Focus on: tasks, deadlines, requests, follow-up items"""
            
            response = self.client.chat.completions.create(
                model=self.config['llm']['model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300
            )
            
            result = json.loads(response.choices[0].message.content)
            self.cache[cache_key] = result
            return result
            
        except Exception as e:
            return [f"Failed to extract: {str(e)}"]
    
    def suggest_response(self, email_content: str, category: str) -> str:
        """Use AI to enhance response templates with context"""
        cache_key = f"response_{hashlib.md5(f'{email_content}{category}'.encode()).hexdigest()}"
        
        if cache_key in self.cache:
            self.cache_hits += 1
            return self.cache[cache_key]
        
        self.cache_misses += 1
        
        try:
            template = self._get_response_template(category)
            prompt = f"""Enhance this response template with context from the email.
Email Category: {category}
Email Content: {email_content[:400]}...
Template: {template}
Return only the enhanced response."""
            
            response = self.client.chat.completions.create(
                model=self.config['llm']['model'],
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config['llm']['temperature']['response_generation'],
                max_tokens=200
            )
            
            result = response.choices[0].message.content
            self.cache[cache_key] = result
            return result
            
        except Exception as e:
            return f"{template} (AI enhancement failed: {str(e)})"
    
    def _get_response_template(self, category: str) -> str:
        """Deterministic response templates - no AI needed"""
        templates = {
            'urgent': 'I understand this is urgent. I will prioritize this and get back to you as soon as possible.',
            'meeting_request': 'Thank you for reaching out. I would be happy to schedule a meeting. Please let me know your availability.',
            'information_request': 'I will gather the information you requested and get back to you promptly.',
            'spam': 'This email appears to be spam and has been automatically filtered.',
            'newsletter': 'Thank you for subscribing to our newsletter.',
            'support_ticket': 'I have received your support request and will address it according to our priority system.'
        }
        return templates.get(category, 'Thank you for your email. I will review and respond accordingly.')

# ============================================================================
# 2. LOGIC CONTROLLER (60-80 lines)
# ============================================================================

class LogicController:
    """Deterministic email processing pipeline showing rule-based decision making"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.confidence_threshold = config['processing']['confidence_threshold']
        self.urgent_keywords = config['urgent_keywords']
    
    def process_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Show the philosophy: deterministic first, AI where it adds value"""
        start_time = time.time()
        
        # 1. DETERMINISTIC: Quick wins with rules
        if self._is_obvious_spam(email_data):
            return self._create_result('spam', 1.0, 'rules', [], 'Spam detected', start_time)
        
        if self._has_urgent_keywords(email_data):
            return self._create_result('urgent', 0.9, 'keywords', ['Prioritize response'], 'Urgent keywords found', start_time)
        
        if self._is_newsletter(email_data):
            return self._create_result('newsletter', 0.95, 'patterns', [], 'Newsletter detected', start_time)
        
        # 2. AI REASONING: Only when context understanding needed
        if self._needs_ai_analysis(email_data):
            return self._create_result('ai_processing_required', 0.0, 'ai_needed', [], 'AI analysis required', start_time)
        
        # 3. FALLBACK: Default handling
        return self._create_result('general', 0.5, 'default', [], 'No clear patterns', start_time)
    
    def _create_result(self, category: str, confidence: float, method: str, action_items: List[str], explanation: str, start_time: float) -> Dict[str, Any]:
        """Helper to create consistent result structure"""
        return {
            'category': category,
            'confidence': confidence,
            'method': method,
            'action_items': action_items,
            'suggested_response': self._get_default_response(category),
            'processing_time': time.time() - start_time,
            'explanation': explanation
        }
    
    def _get_default_response(self, category: str) -> str:
        """Get default response for category"""
        responses = {
            'spam': 'This email has been flagged as spam.',
            'urgent': 'I understand this is urgent. I will prioritize this and get back to you as soon as possible.',
            'newsletter': 'Thank you for subscribing to our newsletter.',
            'general': 'Thank you for your email. I will review and respond accordingly.'
        }
        return responses.get(category, 'Thank you for your email.')
    
    def _is_obvious_spam(self, email_data: Dict[str, Any]) -> bool:
        """Deterministic spam detection - no AI needed"""
        text = f"{email_data.get('subject', '')} {email_data.get('content', '')}".lower()
        spam_indicators = ['you won', 'claim your prize', 'click here now', 'limited time offer', 'act now']
        return any(indicator in text for indicator in spam_indicators)
    
    def _has_urgent_keywords(self, email_data: Dict[str, Any]) -> bool:
        """Deterministic urgent detection - no AI needed"""
        text = f"{email_data.get('subject', '')} {email_data.get('content', '')}".lower()
        return any(keyword in text for keyword in self.urgent_keywords)
    
    def _is_newsletter(self, email_data: Dict[str, Any]) -> bool:
        """Deterministic newsletter detection - no AI needed"""
        content = email_data.get('content', '').lower()
        newsletter_indicators = ['unsubscribe', 'newsletter', 'subscribe', 'marketing', 'promotional']
        return any(indicator in content for indicator in newsletter_indicators)
    
    def _needs_ai_analysis(self, email_data: Dict[str, Any]) -> bool:
        """Determine if AI analysis is needed"""
        content_length = len(email_data.get('content', '').split())
        subject_length = len(email_data.get('subject', '').split())
        return content_length > 50 or subject_length > 8

# ============================================================================
# 3. SIMPLE STORAGE (40-60 lines)
# ============================================================================

class SimpleStorage:
    """Basic data management demonstrating persistence and performance tracking"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.data_dir = Path('./data')
        self.data_dir.mkdir(exist_ok=True)
        
        self.history_file = self.data_dir / 'email_history.json'
        self.stats_file = self.data_dir / 'stats.json'
        self._init_files()
    
    def _init_files(self):
        """Initialize storage files with default structure"""
        if not self.history_file.exists():
            self._save_json(self.history_file, [])
        
        if not self.stats_file.exists():
            self._save_json(self.stats_file, {
                'total_emails': 0, 'ai_calls': 0, 'cache_hits': 0, 'cache_misses': 0,
                'total_processing_time': 0.0, 'cost_estimate': 0.0
            })
    
    def save_email_result(self, email_data: Dict[str, Any], result: Dict[str, Any]):
        """Save email processing result to history"""
        history = self._load_json(self.history_file)
        
        record = {
            'timestamp': datetime.now().isoformat(),
            'email_id': email_data.get('id', 'unknown'),
            'sender': email_data.get('sender', 'unknown'),
            'subject': email_data.get('subject', 'unknown'),
            'result': result
        }
        
        history.append(record)
        self._save_json(self.history_file, history)
        self._update_stats(result)
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        return self._load_json(self.stats_file)
    
    def get_email_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent email processing history"""
        history = self._load_json(self.history_file)
        return history[-limit:] if history else []
    
    def _update_stats(self, result: Dict[str, Any]):
        """Update processing statistics"""
        stats = self._load_json(self.stats_file)
        stats['total_emails'] += 1
        if result.get('method') == 'ai':
            stats['ai_calls'] += 1
            stats['cost_estimate'] += 0.01
        stats['total_processing_time'] += result.get('processing_time', 0.0)
        self._save_json(self.stats_file, stats)
    
    def _load_json(self, file_path: Path) -> Any:
        """Load JSON file with error handling"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {} if 'cache' in str(file_path) else []
    
    def _save_json(self, file_path: Path, data: Any):
        """Save data to JSON file"""
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

# ============================================================================
# 4. EMAIL PROCESSOR CLASS (60-80 lines)
# ============================================================================

class EmailProcessor:
    """Main orchestration showing component coordination and error handling"""
    
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.intelligence = IntelligenceComponent(self.config)
        self.logic = LogicController(self.config)
        self.storage = SimpleStorage(self.config)
        
        self.stats = {'total_emails': 0, 'ai_calls': 0, 'deterministic_calls': 0}
    
    def process_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single email through the complete pipeline"""
        self.stats['total_emails'] += 1
        
        try:
            # Step 1: Try deterministic processing first
            result = self.logic.process_email(email_data)
            
            # Step 2: If AI processing is needed, do it
            if result.get('method') == 'ai_needed':
                self.stats['ai_calls'] += 1
                result = self._complete_ai_processing(email_data, result)
            else:
                self.stats['deterministic_calls'] += 1
            
            # Step 3: Save result and return
            self.storage.save_email_result(email_data, result)
            return result
            
        except Exception as e:
            error_result = {
                'category': 'error', 'confidence': 0.0, 'method': 'error',
                'action_items': [], 'suggested_response': 'An error occurred while processing this email.',
                'processing_time': 0.0, 'explanation': f'Processing failed: {str(e)}'
            }
            
            self.storage.save_email_result(email_data, error_result)
            return error_result
    
    def _complete_ai_processing(self, email_data: Dict[str, Any], initial_result: Dict[str, Any]) -> Dict[str, Any]:
        """Complete AI processing for complex emails"""
        start_time = time.time()
        
        # Use AI for categorization
        ai_result = self.intelligence.categorize_email(
            email_data.get('subject', ''),
            email_data.get('content', '')
        )
        
        # Extract action items
        action_items = self.intelligence.extract_action_items(
            email_data.get('content', '')
        )
        
        # Generate suggested response
        suggested_response = self.intelligence.suggest_response(
            email_data.get('content', ''),
            ai_result.get('category', 'general')
        )
        
        processing_time = time.time() - start_time
        
        return {
            'category': ai_result.get('category', 'unknown'),
            'confidence': ai_result.get('confidence', 0.0),
            'method': 'ai',
            'action_items': action_items,
            'suggested_response': suggested_response,
            'processing_time': processing_time,
            'explanation': ai_result.get('reasoning', 'AI analysis completed')
        }
    
    def batch_process(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process multiple emails in batch"""
        results = []
        start_time = time.time()
        
        for email in emails:
            result = self.process_email(email)
            results.append(result)
        
        total_time = time.time() - start_time
        
        return {
            'total_emails': len(emails),
            'successful': len([r for r in results if r.get('category') != 'error']),
            'failed': len([r for r in results if r.get('category') == 'error']),
            'total_processing_time': total_time,
            'results': results
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive processing statistics"""
        storage_stats = self.storage.get_processing_stats()
        
        return {
            **storage_stats,
            'current_session': self.stats,
            'efficiency_ratio': self._calculate_efficiency_ratio(),
            'cache_efficiency': self._calculate_cache_efficiency()
        }
    
    def _calculate_efficiency_ratio(self) -> float:
        """Calculate how much work AI vs deterministic code is doing"""
        total = self.stats['total_emails']
        ai_calls = self.stats['ai_calls']
        return (total - ai_calls) / total if total > 0 else 0
    
    def _calculate_cache_efficiency(self) -> float:
        """Calculate cache hit rate"""
        intelligence = self.intelligence
        total_cache_ops = intelligence.cache_hits + intelligence.cache_misses
        return intelligence.cache_hits / total_cache_ops if total_cache_ops > 0 else 0

# ============================================================================
# MAIN FUNCTION FOR DEMONSTRATION
# ============================================================================

def main():
    """Demonstrate the email agent system"""
    print("🚀 Initializing Smart Email Assistant...")
    
    try:
        agent = EmailProcessor()
        print("✅ Agent initialized successfully!")
        
        # Example usage
        sample_email = {
            'id': 'email_001',
            'sender': 'colleague@company.com',
            'subject': 'Quick sync on project status',
            'content': 'Hey, can we chat tomorrow around 2pm about the Q4 deliverables? I have some concerns about the timeline we discussed last week.'
        }
        
        print(f"\n📧 Processing sample email: {sample_email['subject']}")
        result = agent.process_email(sample_email)
        
        print(f"📊 Result:")
        print(f"  Category: {result['category']}")
        print(f"  Confidence: {result['confidence']}")
        print(f"  Method: {result['method']}")
        print(f"  Action Items: {result['action_items']}")
        print(f"  Processing Time: {result['processing_time']:.3f}s")
        
        # Show stats
        stats = agent.get_stats()
        print(f"\n📈 Statistics:")
        print(f"  Total Emails: {stats['total_emails']}")
        print(f"  AI Calls: {stats['ai_calls']}")
        print(f"  Efficiency Ratio: {stats['efficiency_ratio']:.2%}")
        print(f"  Cache Efficiency: {stats['cache_efficiency']:.2%}")
        
        print("\n🎉 Email processing demonstration completed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure you have set the OPENAI_API_KEY environment variable")

if __name__ == "__main__":
    main()
