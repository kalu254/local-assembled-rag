"""The assistant host: one bounded loop around a local model (contract §5, plan.md "The loop").

The model works out what the customer means and which lookups to make. Code does the rest: it
checks what the model asks for against the customer's own words, calls the door, builds each
block from a tool result of this turn and from nothing else, and writes every figure.
"""

PROTOCOL_REVISION = "2026-07-28"
CONTEXT_KEY = "com.kalu.mula/context"
