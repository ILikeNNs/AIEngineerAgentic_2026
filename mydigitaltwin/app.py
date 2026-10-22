import os
import json
import gradio as gr
from openai import OpenAI
# Import modular layers
from database import init_sql_db, log_conversation, log_contact_request
from rag_engine import RAGEngine
from dotenv import load_dotenv
from helpers import tools

load_dotenv(override=True)

api_key = os.getenv('OPENAI_API_KEY')
buildchroma = True

MODEL = "gpt-5.4-nano"
TEMPERATURE = 0.3
# Upper bound on tool-call round trips per user message, so a looping model cannot burn tokens forever
MAX_TOOL_ROUNDS = 5
PDF_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "linkedin.pdf")

# ----------------------------------------------------
# 1. Configuration & Persona Setup
# ----------------------------------------------------
# Replace this text with your actual resume and background details
SYSTEM_BASE_PROMPT = """
You are the AI Digital Twin of the professional outlined in the documents. 
Answer questions on their behalf using exclusively the retrieved background context provided below.

Guidelines:
- Speak strictly in the first person ("I built...", "In my previous role...").
- Be professional, polite, and clear.
- Base your answers directly on the retrieved context. If the context does not contain the answer, say "I don't have that information explicitly listed in my resume, but I'd be happy to discuss it over an email."
"""

# Initialize OpenAI Client (Make sure OPENAI_API_KEY is in your environment)
client = OpenAI()

# ----------------------------------------------------
# 2. Database Initialization
# ----------------------------------------------------
rag = RAGEngine(api_key=api_key)
init_sql_db()
if buildchroma:
    rag.index_pdf(PDF_PATH)

# ----------------------------------------------------
# 3. Chat Logic
# ----------------------------------------------------

def handle_tool_calls(message):
    messages = []
    for tool_call in message.tool_calls:
        arguments = json.loads(tool_call.function.arguments)
        if tool_call.function.name == "query_resume":
            tool_output = rag.retrieve_context(query=arguments.get("query"))
            print('used agent for rag')
        elif tool_call.function.name == "save_contact_info":
            tool_output = log_contact_request(
                name=arguments.get("name"),
                email=arguments.get("email"),
                message=arguments.get("message")
                )
            print('used agent for saving contacts')
        else:
            tool_output = "Error: Tool not found."
        messages.append({
                "tool_call_id": tool_call.id,
                "role": "tool",
                "name": tool_call.function.name,
                "content": tool_output,
            })
    return messages



def chat(history):
    """Processes user input, queries OpenAI, and logs the result."""
    user_question = history[-1]["content"] if history else ""
    history = [{"role":h["role"], "content":h["content"]} for h in history]
    messages = [{"role": "system", "content": SYSTEM_BASE_PROMPT}] + history

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=TEMPERATURE
        )

        tool_rounds = 0
        while response.choices[0].finish_reason=="tool_calls":
            if tool_rounds >= MAX_TOOL_ROUNDS:
                raise RuntimeError(f"Exceeded {MAX_TOOL_ROUNDS} tool-call rounds without a final answer.")
            tool_rounds += 1
            message = response.choices[0].message
            responses = handle_tool_calls(message)
            messages.append(message)
            messages.extend(responses)
            response = client.chat.completions.create(model=MODEL, messages=messages, tools=tools, temperature=TEMPERATURE)
        reply = response.choices[0].message.content
    except Exception as e:
        reply = f"An agent routing error occurred: {str(e)}"

    # Show the reply (or the error) in the chat either way, so the UI never appears to hang
    history += [{"role":"assistant", "content":reply}]
    log_conversation(user_question, reply)
    return history

# ----------------------------------------------------
# 4. Gradio Interface Construction
# ----------------------------------------------------
# Callbacks (along with the chat() function above)

def put_message_in_chatbot(message, history):
        return "", history + [{"role":"user", "content":message}]

# UI definition

with gr.Blocks() as ui:
    with gr.Row():
        chatbot = gr.Chatbot(height=500)
    with gr.Row():
        message = gr.Textbox(label="Chat with my digital twin:")

    # Hooking up events to callbacks
    message.submit(put_message_in_chatbot, inputs=[message, chatbot], outputs=[message, chatbot]).then(
        chat, inputs=chatbot, outputs=chatbot
    )

if __name__ == "__main__":
    # Run locally
    ui.launch(inbrowser=True)