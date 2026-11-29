"""The chat brain (M7, decision D-AI-01): which provider answers open questions in chat.

`providers` holds the interface and the Demo provider (plus not-enabled stubs for Claude and
Ollama), `gemini` the Gemini API provider, `persona` the Village Assistant's system prompt and
`brain` the owner's choice (Demo by default; Gemini only after the owner turns it on).

This is separate from `app.providers`, which turns a TASK into an agent's reply.
"""
