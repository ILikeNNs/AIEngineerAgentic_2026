# app.py
import asyncio
import logging
import re
import gradio as gr
from orchestrator import run_financial_research, UnsafeInputError
from dotenv import load_dotenv

load_dotenv(override=True)

# --- ENABLE NATIVE AGENT TRACING LOGS ---
# This forces the OpenAI Agents SDK to log all internal agent/guardrail states
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
# Optional: Set to DEBUG for deep payload inspection
logging.getLogger("agents").setLevel(logging.INFO)

# Letters, digits, dots and dashes (e.g. NVDA, BRK.B, BF-B, 7203.T). Anything else never reaches an LLM.
TICKER_PATTERN = re.compile(r"[A-Z0-9][A-Z0-9.\-]{0,11}")

def gradio_wrapper(ticker_input: str) -> str:
    """Bridge function to run async agent pipelines and handle security exceptions."""
    ticker = (ticker_input or "").strip().upper()
    if not TICKER_PATTERN.fullmatch(ticker):
        return "⚠️ Please enter a valid stock ticker (e.g., NVDA, AAPL)."
    
    try:
        # Standard synchronous wrapper execution for our async workflow
        report_output = asyncio.run(run_financial_research(ticker))
        return report_output
    except UnsafeInputError as guardrail_error:
        return f"❌ **Security Guardrail Triggered:** {guardrail_error.reason}"
    except Exception as e:
        return f"⚠️ An unexpected error occurred: {str(e)}"

# Layout Composition Build
with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🤖 Secure Agentic AI Investment Dashboard")
    ticker_txt = gr.Textbox(label="Stock Ticker Symbol", placeholder="e.g. NVDA or AAPL")
    submit_btn = gr.Button("Generate Memo", variant="primary")
    memo_output = gr.Markdown(label="Generated Report")
            
    # Connect trigger mapping hooks
    submit_btn.click(fn=gradio_wrapper, inputs=[ticker_txt], outputs=[memo_output])
    ticker_txt.submit(fn=gradio_wrapper, inputs=[ticker_txt], outputs=[memo_output])

if __name__ == "__main__":
    demo.launch(inbrowser=True)
