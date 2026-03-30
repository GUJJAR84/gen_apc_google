# Required by `adk web` to discover the agent package.
# It imports root_agent so the ADK CLI can find it automatically.

from .agent import root_agent  # noqa: F401
