"""One optional live Groq inference request; GROQ_API_KEY must be set."""
from agentlab.runtime import GroqProvider, Message

completion = GroqProvider().complete([Message("user", "Reply with exactly: LIVE_INFERENCE_OK")], max_tokens=30)
print(completion.text)
print(f"model={completion.model}; input_tokens={completion.input_tokens}; output_tokens={completion.output_tokens}")
