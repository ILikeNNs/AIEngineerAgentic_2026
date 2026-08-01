### Summary

This subdirectory contains code related an LLM-based financial advisor, a collection of LLMs capable of answering questions about a specific company stock.

### Agents used

There are four agents working in the project:
- a financial data agent that finds the latest financial data for the ticker using the OpenAI's WebSearchTool
- a sentiment analysis agent that finds the latest articles about a specific company stock, and evaluates the sentiment of these recent pieces of news (runs concurrently to the financial data agent)
- a strategist agent that uses the financial and sentiment data to create a memo with a financial recommendation
- a guardrail agent that makes sure the input is not malicious

### Modules written

The project is modularized (as it should be):
- **app.py** contains code for the Gradio-based web UI
- **agents_config.py** contains agent definitions based on OpenAI Python SDK
- **orchestrator.py** contains the orchestration of the process leading to a financial recommendation