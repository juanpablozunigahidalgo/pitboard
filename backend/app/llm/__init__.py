"""Language-model port for plain-language task capture.

Ollama and any OpenAI-compatible host implement the same `complete` method.
If neither can answer, the capture service uses the rules in `fallback.py`.
"""
