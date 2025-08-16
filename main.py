"""
Example multi-agent orchestration system for complex document processing.

This example demonstrates:
- Hierarchical task decomposition
- Dynamic agent team formation
- Episodic memory learning
- Consensus-based validation
- Cost-optimized execution
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any

from core.orchestrator import Orchestrator, Task, TaskType, TaskPriority
from core.agent_registry import AgentRegistry
from memory.episodic_memory import EpisodicMemory
from agents import (
    DocumentAnalyzer,
    DataExtractor,
    LegalReviewer,
    FinancialAnalyzer,
    SummaryGenerator
)

# Configure logging
import structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


async def main():
    """Main application demonstrating multi-agent orchestration."""
    logger.info("Starting Multi-Agent Orchestration System")
    
    try:
        # Initialize core systems
        logger.info("Initializing core systems...")
        registry = AgentRegistry()
        memory = EpisodicMemory()
        orchestrator = Orchestrator(registry, memory)
        
        # Register specialized agents
        logger.info("Registering specialized agents...")
        agents = [
            DocumentAnalyzer("doc-analyzer-001"),
            DataExtractor("data-extractor-001"),
            LegalReviewer("legal-reviewer-001"),
            FinancialAnalyzer("financial-analyzer-001"),
            SummaryGenerator("summary-gen-001")
        ]
        
        for agent in agents:
            agent_card = await agent.register_capabilities()
            await registry.register(agent_card)
            await agent.connect_to_orchestrator(orchestrator)
            logger.info(f"Agent registered: {agent.name} ({agent.agent_id})")
        
        # Submit complex task
        logger.info("Submitting complex task for analysis...")
        task = Task(
            id="contract-portfolio-analysis-001",
            type=TaskType.ANALYSIS,
            description="Analyze 50 contracts for risk assessment and financial impact",
            requirements={
                "extract_key_terms": True,
                "identify_risks": True,
                "financial_impact": True,
                "generate_report": True,
                "compliance_check": True
            },
            constraints={
                "max_cost": 10.0,  # $10 budget
                "deadline": datetime.utcnow() + timedelta(hours=2),
                "accuracy_threshold": 0.9
            },
            priority=TaskPriority.HIGH,
            estimated_cost=8.0,
            estimated_duration=timedelta(hours=1.5)
        )
        
        # Orchestrator decomposes task
        logger.info("Decomposing task into subtasks...")
        task_graph = await orchestrator.decompose_task(task)
        logger.info(f"Task decomposed into {len(task_graph.subtasks)} subtasks")
        
        # Display task decomposition
        print("\n" + "="*80)
        print("TASK DECOMPOSITION")
        print("="*80)
        for i, subtask in enumerate(task_graph.subtasks, 1):
            print(f"{i}. {subtask.description}")
            print(f"   Capabilities: {', '.join(subtask.required_capabilities)}")
            print(f"   Estimated Cost: ${subtask.estimated_cost:.2f}")
            print(f"   Estimated Time: {subtask.estimated_duration}")
            print(f"   Dependencies: {subtask.dependencies}")
            print()
        
        # Form optimal team
        logger.info("Forming optimal agent team...")
        team = await orchestrator.form_team(task_graph.required_capabilities())
        logger.info(f"Team formed with {len(team.agents)} agents")
        
        print("="*80)
        print("AGENT TEAM FORMATION")
        print("="*80)
        print(f"Team ID: {team.team_id}")
        print(f"Total Capabilities: {len(team.capabilities)}")
        print(f"Estimated Cost: ${team.total_cost:.2f}")
        print(f"Estimated Completion Time: {team.estimated_completion_time}")
        print(f"Load Balance Score: {team.load_balance_score:.2f}")
        print()
        print("Team Members:")
        for i, agent in enumerate(team.agents, 1):
            print(f"{i}. {agent.name} ({agent.id})")
            print(f"   Capabilities: {[cap.name for cap in agent.capabilities]}")
            print(f"   Status: {agent.status.value}")
            print()
        
        # Execute with monitoring
        logger.info("Creating execution plan...")
        execution_plan = await orchestrator.orchestrate_workflow(task_graph)
        
        # Progress monitoring
        async def progress_monitor():
            """Monitor execution progress."""
            while not execution_plan.is_complete():
                status = await orchestrator.monitor_execution(execution_plan)
                print(f"\rProgress: {status.completed_tasks}/{status.total_tasks} tasks "
                      f"({status.progress_percentage:.1f}%) | "
                      f"Cost: ${status.current_cost:.2f} | "
                      f"Status: {status.status.value}", end="")
                await asyncio.sleep(2)
            print()  # New line after progress
        
        # Start execution
        logger.info("Starting task execution...")
        monitor_task = asyncio.create_task(progress_monitor())
        
        # Simulate execution (in production, this would be real agent execution)
        await simulate_execution(execution_plan, team)
        
        # Wait for monitoring to complete
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass
        
        # Form episode and learn
        logger.info("Forming episode for learning...")
        episode = await memory.form_episode(
            task_id=task.id,
            task=task.__dict__,
            decomposition=task_graph.__dict__,
            agent_actions=generate_agent_actions(team),
            outcomes=generate_execution_outcomes(),
            metrics=generate_performance_metrics(),
            cost=generate_cost_breakdown()
        )
        
        # Extract patterns for future optimization
        patterns = await memory.extract_patterns(episode)
        logger.info(f"Learned {len(patterns)} patterns from execution")
        
        # Update agent memories
        logger.info("Updating agent memories...")
        for agent in team.agents:
            await memory.update_agent_memory(agent.id, episode)
        
        # Generate final report
        report = generate_final_report(task, team, episode)
        print("\n" + "="*80)
        print("FINAL EXECUTION REPORT")
        print("="*80)
        print(report)
        
        # Retrieve similar past episodes for comparison
        logger.info("Retrieving similar past episodes...")
        similar_episodes = await memory.retrieve_similar_episodes(
            context={"type": "contract_analysis", "domain": "legal"},
            k=5
        )
        
        if similar_episodes:
            print(f"\nFound {len(similar_episodes)} similar past executions")
            print("Performance comparison:")
            for ep in similar_episodes:
                print(f"  - {ep.task.get('description', 'Unknown task')}: "
                      f"Confidence: {ep.confidence_score:.2f}")
        
        # System health check
        logger.info("Performing system health check...")
        health_status = await registry.get_system_health()
        print(f"\nSystem Health: {health_status['status']}")
        print(f"Total Agents: {health_status['total_agents']}")
        print(f"Healthy Agents: {health_status['healthy_agents']}")
        print(f"Health Percentage: {health_status['health_percentage']:.1f}%")
        
        logger.info("Multi-agent orchestration demonstration completed successfully")
        
    except Exception as e:
        logger.error("Application execution failed", error=str(e))
        raise


async def simulate_execution(execution_plan, team):
    """Simulate task execution for demonstration purposes."""
    logger.info("Simulating task execution...")
    
    # Simulate subtask execution
    for i, subtask in enumerate(execution_plan.task_graph.subtasks):
        # Simulate work time
        await asyncio.sleep(1)
        
        # Mark subtask as completed
        execution_plan.completed_tasks.add(subtask.id)
        
        # Update progress
        progress = len(execution_plan.completed_tasks) / len(execution_plan.task_graph.subtasks)
        logger.info(f"Subtask {i+1} completed: {subtask.description} "
                   f"(Progress: {progress:.1%})")
    
    # Mark execution as complete
    execution_plan.current_status = "completed"


def generate_agent_actions(team):
    """Generate simulated agent actions for episode formation."""
    actions = []
    
    for agent in team.agents:
        actions.append({
            "agent_id": agent.id,
            "capability": agent.capabilities[0].name if agent.capabilities else "unknown",
            "action": f"Executed {agent.capabilities[0].name if agent.capabilities else 'task'}",
            "timestamp": datetime.utcnow().isoformat(),
            "success": True
        })
    
    return actions


def generate_execution_outcomes():
    """Generate simulated execution outcomes."""
    return [
        {
            "type": "task_completion",
            "success": True,
            "accuracy": 0.95,
            "completion_time": "00:45:00",
            "error_type": None
        },
        {
            "type": "quality_check",
            "success": True,
            "quality_score": 0.92,
            "validation_passed": True,
            "error_type": None
        }
    ]


def generate_performance_metrics():
    """Generate simulated performance metrics."""
    return {
        "accuracy": 0.95,
        "completion_time": 2700,  # seconds
        "cost_efficiency": 0.88,
        "resource_utilization": 0.85,
        "error_rate": 0.05
    }


def generate_cost_breakdown():
    """Generate simulated cost breakdown."""
    return {
        "total_cost": 7.50,
        "agent_costs": {
            "document_analysis": 2.00,
            "data_extraction": 1.50,
            "legal_review": 2.00,
            "financial_analysis": 1.50,
            "report_generation": 0.50
        },
        "infrastructure_cost": 0.25,
        "cost_savings": 0.50
    }


def generate_final_report(task, team, episode):
    """Generate final execution report."""
    report = f"""
Task Execution Summary
=====================

Task: {task.description}
Task ID: {task.id}
Status: COMPLETED
Completion Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}

Team Composition
----------------
Team Size: {len(team.agents)} agents
Team Capabilities: {len(team.capabilities)} total capabilities
Load Balance Score: {team.load_balance_score:.2f}

Execution Results
-----------------
Total Subtasks: {len(episode.decomposition.get('subtasks', []))}
Confidence Score: {episode.confidence_score:.2f}
Performance Metrics: {episode.performance_metrics}
Cost Analysis: ${episode.cost_analysis.get('total_cost', 0):.2f}

Learning Outcomes
-----------------
Patterns Extracted: {len(episode.learned_patterns)}
Memory Value: High
Recommendations: Consider similar task patterns for future optimization

Next Steps
-----------
1. Review extracted patterns for process improvement
2. Update agent capabilities based on learning
3. Optimize team composition for similar tasks
4. Monitor pattern usage and success rates
"""
    return report


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
    except Exception as e:
        print(f"Application failed: {e}")
        raise
