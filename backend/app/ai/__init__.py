"""The chat brain (M7, decision D-AI-01 revised): which provider answers open questions in chat.

`providers` holds the interface, the Demo provider and the not-enabled Claude API stub, `ollama`
the local Ollama provider, `persona` the Village Assistant's system prompt and `brain` the owner's
choice (Demo by default; Ollama only after the owner turns it on).

This is separate from `app.providers`, which turns a TASK into an agent's reply.
"""
