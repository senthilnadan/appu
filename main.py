import asyncio
from appu.transport.queue_manager import QueueManager, Message
from appu.ui.appu_ui import AppuUI
from appu.agent.mock_agent import MockAgent
from appu.mcp.host_bridge import MCPHostBridge
from appu.orchestrator import InputOrchestrator
from appu.kernel import AppuKernel

   


async def main():
    # AC-Refactor: Decoupled Queues
    # input_queue: Raw user input (UI -> Orchestrator)
    # message_queue: System bus (Orchestrator -> Kernel)
    # ui_queue: Kernel -> UI (Interventions, Completions)
    
    input_queue = QueueManager()
    message_queue = QueueManager()
    ui_queue = QueueManager()
    
    # Independent Components
    ui = AppuUI(input_queue, message_queue, ui_queue=ui_queue)
    # Host Bridge now manages its own internal queue
    host_bridge = MCPHostBridge(queue_manager=message_queue)
    
    # Initialize LangChain Adapter
    from appu.mcp.adapters.langchain_adapter import LangChainMCPAdapter
    lc_adapter = LangChainMCPAdapter(host_bridge)
    
    # Agents Configuration (Spec-based)
    # Kernel uses Factory to spin up agents with injected deps
    from appu.agent.spec import AgentSpec
    
    from appu.tools.math_basic import add, sub, mul, div
    from appu.agent.calculator import CalculatorAgent
    from appu.agent.llm_agent import LLMAgent
    from appu.agent.llm_agent import LLMAgent
    from appu.resources import ResourceResolver

    # Initialize Resource Resolver
    resolver = ResourceResolver()
    
    # Create and register LLM
    llm_config = {
        "model_name": "qwen2.5:3b",
        "api_base": "http://localhost:11434",
        "temperature": 0.7
    }
    llm_instance = resolver.create_llm(llm_config)

    registry = {
        "appu": AgentSpec(
            agent_class=MockAgent, 
            config={"behavior": "default"},
            description="General assistant"
        ),
        "security": AgentSpec(
            agent_class=MockAgent, 
            config={"behavior": "intervention"},
            description="Security auditor"
        ),
        "calc": AgentSpec(
            agent_class=CalculatorAgent,
            config={},
            native_tools=[add, sub, mul, div],
            description="Simple calculator"
        ),
        "llm": AgentSpec(
            agent_class=LLMAgent,
            config={
                "llm": llm_instance
            },
            native_tools=[add, sub, mul, div], # Giving it math super powers + bridge tools!
            description="Ollama Reasoning Agent"
        )
    }
    
    agent_names = list(registry.keys())
    orchestrator = InputOrchestrator(input_queue, message_queue, agent_names, default_agent="appu")
    await orchestrator.start()
    
    host_bridge.start()

    # ---------------------------------------------------------
    # Central Message Router
    # ---------------------------------------------------------
    # Kernel is now a Generic Router + Agent Dispatcher
    kernel = AppuKernel(message_queue, registry, adapter=lc_adapter)
    
    # Subscriptions (Wiring)
    kernel.subscribe("ui.intervene", ui_queue)
    kernel.subscribe("agent.completion", ui_queue)
    # Wiring: Subscribe Bridge's internal queue to 'ui.response'
    kernel.subscribe("ui.response", host_bridge.queue)
    
    kernel.start()
    
    # Run UI (blocks until exit)
    try:
        await ui.run()
    finally:
        await kernel.stop()
        await host_bridge.stop()
        await orchestrator.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
