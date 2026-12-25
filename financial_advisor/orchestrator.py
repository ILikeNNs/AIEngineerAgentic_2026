# orchestrator.py
import asyncio
from agents import Runner
from agents_config import (
    UnsafeInputError,
    check_input_safety,
    financial_data_agent,
    sentiment_agent,
    strategist_agent,
)

async def run_financial_research(ticker: str) -> str:
    """Executes parallel agent research and handles final aggregation synthesis."""
    # Check the input once, before any web search starts. Raises UnsafeInputError if flagged.
    await check_input_safety(ticker)

    # Run the background web lookups concurrently.
    data_task = Runner.run(
        starting_agent=financial_data_agent,
        input=f"Find the latest financial data for ticker: {ticker}"
    )
    
    sentiment_task = Runner.run(
        starting_agent=sentiment_agent,
        input=f"Search for recent news and evaluate public market sentiment for ticker: {ticker}"
    )
    
    data_result, sentiment_result = await asyncio.gather(data_task, sentiment_task)
    financial_report = data_result.final_output
    sentiment_report = sentiment_result.final_output
    
    strategist_prompt = f"Synthesize an Investment Memo for {ticker} using: {financial_report} and {sentiment_report}"
    
    # Generate finalized structural narrative
    final_memo_result = await Runner.run(
        starting_agent=strategist_agent,
        input=strategist_prompt
    )
    
    return final_memo_result.final_output
