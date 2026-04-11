import gradio as gr
import inspect

print("Dataframe signature:")
print(inspect.signature(gr.Dataframe.__init__))
