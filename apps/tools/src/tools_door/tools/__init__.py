"""One file a tool: its description, its schema, and how its arguments map onto the plain API."""
from tools_door.tools import lookup_fee

# Every tool the door has. A name outside this is not the door's, wherever it came from.
NAMES: frozenset[str] = frozenset({lookup_fee.NAME})
