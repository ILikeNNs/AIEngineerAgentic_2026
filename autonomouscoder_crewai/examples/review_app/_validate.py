import gradio as gr
from app import create_ui

def test_ui_creation():
    demo = create_ui()
    assert isinstance(demo, gr.Blocks), "create_ui() did not return a gr.Blocks instance"

if __name__ == "__main__":
    test_ui_creation()
