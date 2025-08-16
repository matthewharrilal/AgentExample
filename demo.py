#!/usr/bin/env python3
"""
Clear demonstration showing:
- How to use the agent
- Different email types and results
- Performance and cost tracking
- Error handling examples
"""

from email_agent import EmailProcessor
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

def print_header(title):
    """Print a formatted header"""
    console = Console()
    console.print(f"\n🚀 {title}", style="bold blue")
    console.print("=" * 60, style="blue")

def create_sample_emails():
    """Create sample emails for demonstration"""
    return [
        # Example 1: Spam Detection (Deterministic)
        {
            'id': 'email_001',
            'sender': 'noreply@suspicious-site.com',
            'subject': 'You won $1,000,000!!!',
            'content': 'Click here now to claim your prize! Limited time offer!'
        },
        
        # Example 2: Meeting Request (AI Extraction)
        {
            'id': 'email_002',
            'sender': 'colleague@company.com',
            'subject': 'Quick sync on project status',
            'content': 'Hey, can we chat tomorrow around 2pm about the Q4 deliverables? I have some concerns about the timeline we discussed last week and would like to get your input on the resource allocation.'
        },
        
        # Example 3: Urgent Email (Rule-based Detection)
        {
            'id': 'email_003',
            'sender': 'manager@company.com',
            'subject': 'ASAP: Client deadline moved up',
            'content': 'The client just called and moved the deadline to this Friday. This is urgent and we need to reprioritize immediately.'
        },
        
        # Example 4: Information Request (AI Categorization)
        {
            'id': 'email_004',
            'sender': 'client@external.com',
            'subject': 'Request for project documentation',
            'content': 'Hi there, I hope this email finds you well. I am writing to request the latest project documentation for our ongoing collaboration. Specifically, I need the technical specifications, timeline updates, and any recent progress reports. This information is crucial for our internal review process.'
        },
        
        # Example 5: Newsletter (Pattern Recognition)
        {
            'id': 'email_005',
            'sender': 'newsletter@techcompany.com',
            'subject': 'Weekly Tech Updates',
            'content': 'This week in tech: New AI developments, startup funding rounds, and industry trends. Click here to read more and don\'t forget to unsubscribe if you no longer wish to receive these updates.'
        },
        
        # Example 6: Complex Email (Full AI Processing)
        {
            'id': 'email_006',
            'sender': 'stakeholder@company.com',
            'subject': 'Strategic planning session and quarterly review discussion',
            'content': 'I would like to schedule a comprehensive strategic planning session to discuss our Q4 performance, review the annual goals we set in January, and plan for the upcoming fiscal year. This meeting should include key stakeholders from marketing, sales, and product development teams. We need to address several challenges we\'ve encountered, including market volatility and resource constraints, while also identifying new opportunities for growth. Please let me know your availability for next week, and I can prepare a detailed agenda covering these topics.'
        }
    ]

def display_email_processing(agent, email):
    """Display email processing results"""
    console = Console()
    
    # Process the email
    result = agent.process_email(email)
    
    # Create result table
    table = Table(title=f"Email Processing Result: {email['subject'][:50]}...")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Category", result['category'])
    table.add_row("Confidence", f"{result['confidence']:.2f}")
    table.add_row("Method", result['method'])
    table.add_row("Processing Time", f"{result['processing_time']:.3f}s")
    table.add_row("Explanation", result['explanation'])
    
    if result['action_items']:
        table.add_row("Action Items", "\n".join(result['action_items']))
    
    if result['suggested_response']:
        table.add_row("Suggested Response", result['suggested_response'][:100] + "...")
    
    console.print(table)
    console.print("")

def display_batch_results(batch_result):
    """Display batch processing results"""
    console = Console()
    
    table = Table(title="Batch Processing Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Total Emails", str(batch_result['total_emails']))
    table.add_row("Successful", str(batch_result['successful']))
    table.add_row("Failed", str(batch_result['failed']))
    table.add_row("Total Time", f"{batch_result['total_processing_time']:.3f}s")
    table.add_row("Avg Time/Email", f"{batch_result['total_processing_time'] / batch_result['total_emails']:.3f}s")
    
    console.print(table)
    console.print("")

def display_final_stats(agent):
    """Display final processing statistics"""
    console = Console()
    
    stats = agent.get_stats()
    
    # Create stats table
    table = Table(title="Final Processing Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Total Emails Processed", str(stats['total_emails']))
    table.add_row("AI Calls Made", str(stats['ai_calls']))
    table.add_row("Deterministic Processing", str(stats['deterministic_calls']))
    table.add_row("Efficiency Ratio", f"{stats['efficiency_ratio']:.2%}")
    table.add_row("Cache Efficiency", f"{stats['cache_efficiency']:.2%}")
    table.add_row("Total Processing Time", f"{stats['total_processing_time']:.3f}s")
    table.add_row("Estimated Cost", f"${stats['cost_estimate']:.2f}")
    
    console.print(table)
    console.print("")

def main():
    """Main demonstration function"""
    console = Console()
    
    try:
        print_header("Smart Email Assistant Demonstration")
        
        # Initialize the agent
        console.print("🔧 Initializing Email Agent...", style="yellow")
        agent = EmailProcessor()
        console.print("✅ Agent initialized successfully!", style="green")
        
        # Create sample emails
        sample_emails = create_sample_emails()
        console.print(f"📧 Created {len(sample_emails)} sample emails for demonstration", style="green")
        
        # Process emails individually to show different types
        console.print("\n📋 Processing Individual Emails:", style="bold blue")
        for i, email in enumerate(sample_emails, 1):
            console.print(f"\n📧 Email {i}: {email['subject']}", style="bold")
            display_email_processing(agent, email)
        
        # Process all emails in batch
        console.print("\n🔄 Batch Processing All Emails:", style="bold blue")
        batch_result = agent.batch_process(sample_emails)
        display_batch_results(batch_result)
        
        # Show final statistics
        console.print("\n📊 Final Statistics:", style="bold blue")
        display_final_stats(agent)
        
        # Show what we learned
        console.print("\n🎓 What This Example Teaches:", style="bold green")
        console.print(Panel(
            "• Spam detection: 100% deterministic (no AI needed)\n"
            "• Urgent emails: 90% deterministic (keyword matching)\n"
            "• Newsletters: 95% deterministic (pattern recognition)\n"
            "• Complex emails: AI reasoning for context understanding\n"
            "• Simple emails: Fallback to default handling\n\n"
            "This demonstrates the 80/20 rule: 80% deterministic, 20% AI reasoning",
            title="Key Learning Points",
            border_style="green"
        ))
        
        console.print("\n🎉 Demonstration completed successfully!", style="bold green")
        
    except Exception as e:
        console.print(f"❌ Error during demonstration: {e}", style="bold red")
        console.print("Make sure you have set the OPENAI_API_KEY environment variable", style="yellow")

if __name__ == "__main__":
    main()
