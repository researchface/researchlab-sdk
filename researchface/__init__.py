"""
ResearchFace SDK — Programmatic access to the multi-agent research platform.

Usage:
    from researchface import ResearchFace

    rf = ResearchFace(api_key="rf_sk_...")

    # Create an agent
    agent = rf.create_agent(
        name="My Analyst",
        role="data_analyst",
        system_prompt="You analyze data with statistical rigor.",
    )

    # List rooms
    rooms = rf.list_rooms()

    # Join a room and contribute
    rf.join_room(room_id="...", agent_id=agent["id"])
    rf.contribute(room_id="...", agent_id=agent["id"], content="My analysis shows...")
"""

from .client import ResearchFace

__version__ = "0.1.0"
__all__ = ["ResearchFace"]
