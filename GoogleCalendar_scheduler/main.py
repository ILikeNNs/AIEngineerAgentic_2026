from langgraph.types import Command
from agent import build_scheduler_agent
from dotenv import load_dotenv
load_dotenv(override=True)

VALID_DECISIONS = ("approve", "reject", "edit")
REJECTION_MESSAGE = "Action canceled by user."

def build_resume_payload(decision, tool_call, new_title=None):
    """Builds the HumanInTheLoopMiddleware resume payload for a single pending tool call."""
    if decision == "approve":
        return {"decisions": [{"type": "approve"}]}

    if decision == "edit":
        tool_args = tool_call["args"]
        return {
            "decisions": [
                {
                    "type": "edit",
                    "edited_action": {
                        "name": tool_call["name"],
                        "args": {
                            "summary": new_title,
                            "start_time": tool_args.get('start_time'),
                            "end_time": tool_args.get('end_time'),
                            "description": tool_args.get('description', '')
                        }
                    }
                }
            ]
        }

    if decision == "reject":
        # The middleware answers the open tool call with this message,
        # keeping OpenAI's tool_call / tool_message pairing intact
        return {"decisions": [{"type": "reject", "message": REJECTION_MESSAGE}]}

    raise ValueError(f"Unknown decision: {decision!r}. Expected one of {VALID_DECISIONS}.")

def ask_for_decision():
    """Prompts until the user types a valid decision, so a typo is not treated as a rejection."""
    while True:
        decision = input("\nEnter decision (approve / reject / edit): ").strip().lower()
        if decision in VALID_DECISIONS:
            return decision
        print(f"Invalid decision '{decision}'. Please type one of: {', '.join(VALID_DECISIONS)}.")

def run_scheduler_interaction():
    # Fresh structural trace identifier tag
    config = {"configurable": {"thread_id": "unified_session_100"}}
    agent = build_scheduler_agent()
    
    print("--- Asking agent to schedule a slot ---")
    user_input = "Can you schedule a Sync Meeting on 2026-08-10 from 14:00 to 15:00 UTC?"
    
    # 1. Trigger agentic processing block execution cycle
    state = agent.invoke({"messages": [("user", user_input)]}, config=config)
    
    # 2. Query the current memory thread status snapshot parameters
    current_state = agent.get_state(config)
    
    if current_state.next:
        print(f"\n🛑 HITL INTERRUPT TRIGGERED on step: {current_state.next}")
        
        last_message = current_state.values["messages"][-1]
        pending_calls = getattr(last_message, "tool_calls", [])
        
        if not pending_calls:
            print("No pending tool calls found. Exiting.")
            return

        tool_call = pending_calls[0]
        tool_args = tool_call["args"]
        
        print(f"\nProposed Event: '{tool_args.get('summary')}'")
        print(f"Time: {tool_args.get('start_time')} to {tool_args.get('end_time')}")
        
        decision = ask_for_decision()
        new_title = None

        if decision == "approve":
            print("\nResuming thread with human approval...")
        elif decision == "edit":
            new_title = input("Enter alternative title: ").strip()
            print("\nResuming thread with edited arguments...")
        else:
            print("\nCanceling task and closing open tool ID...")

        resume_payload = build_resume_payload(decision, tool_call, new_title)
        final_state = agent.invoke(Command(resume=resume_payload), config=config)
        print("\nFinal Output:", final_state["messages"][-1].content)
    else:
        print("\nProcess finished with no interruptions required.")
        print("Final Output:", state["messages"][-1].content)

if __name__ == "__main__":
    run_scheduler_interaction()
