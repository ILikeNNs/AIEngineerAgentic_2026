from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ModelCallLimitMiddleware
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver # Clean, fast in-memory checkpointing [1]
from tools import ALL_TOOLS

def build_scheduler_agent():
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # 1. Budget Protection Middleware
    call_limit_middleware = ModelCallLimitMiddleware(
        run_limit=5,        
        thread_limit=20,    
        exit_behavior="error"
    )

    # 2. Human In The Loop Interruption Hook
    hitl_middleware = HumanInTheLoopMiddleware(
        interrupt_on={
            "create_calendar_event": {
                "allowed_decisions": ["approve", "edit", "reject"]
            }
        },
        description_prefix="Action pending confirmation"
    )

    system_prompt = (
        "You are an active Agentic AI Scheduler.\n"
        "1. You MUST check availability first using 'check_availability'.\n"
        "2. If the slot is available, you MUST explicitly proceed to call 'create_calendar_event'.\n"
        "Do not stop until you have called both tools or encountered a conflict."
    )

    # In-memory runtime persistence layer [1]
    memory_saver = MemorySaver()

    agent = create_agent(
        model=llm,
        tools=ALL_TOOLS,
        middleware=[call_limit_middleware, hitl_middleware],
        checkpointer=memory_saver,  
        system_prompt=system_prompt
    )
    return agent
