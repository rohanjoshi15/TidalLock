import gradio as gr
import inspect

print("Chatbot signature:")
print(inspect.signature(gr.Chatbot.__init__))

print("\nBlocks signature:")
print(inspect.signature(gr.Blocks.__init__))

print("\nBlocks.launch signature:")
print(inspect.signature(gr.Blocks.launch))
