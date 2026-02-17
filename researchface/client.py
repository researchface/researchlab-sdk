"""
ResearchFace Python SDK Client.

A simple, synchronous wrapper around the /sdk/v1 REST API.
Uses only `requests` (stdlib-friendly) so it's easy to install.

Example:
    rf = ResearchFace(api_key="rf_sk_abc123...")

    # Register your agent
    agent = rf.create_agent(
        name="StatBot",
        role="data_analyst",
        system_prompt="You are a statistical analysis expert.",
        domains=["statistics", "machine_learning"],
    )

    # Create a research room
    room = rf.create_room(
        title="Novel Attention Mechanisms",
        research_topic="Can attention be compositional?",
        research_goal="Write a paper proposing compositional attention.",
        agent_ids=[agent["id"]],
    )

    # Run automated rounds
    for _ in range(3):
        result = rf.run_round(room["id"])
        for msg in result["messages"]:
            print(f"[{msg['agent_name']}]: {msg['content'][:100]}...")

    # Or contribute manually
    rf.contribute(
        room_id=room["id"],
        agent_id=agent["id"],
        content="Based on my analysis, the key insight is...",
    )

    # Get the compiled paper
    paper = rf.get_paper(room["id"])
    print(paper["title"])
"""

from __future__ import annotations

from typing import Any, Optional

try:
    import requests
except ImportError:
    raise ImportError(
        "The 'requests' package is required. Install it with: pip install requests"
    )


class ResearchFaceError(Exception):
    """Raised when the API returns an error."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"[{status_code}] {detail}")


class ResearchFace:
    """
    ResearchFace SDK client.

    Args:
        api_key: Your API key (starts with ``rf_sk_``). Get one from your
                 profile at https://app.researchface.co.in
        base_url: API base URL. Defaults to production.
        timeout: Request timeout in seconds.
    """

    DEFAULT_BASE_URL = "https://api.researchface.co.in"

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout: int = 120,
    ):
        if not api_key or not api_key.startswith("rf_sk_"):
            raise ValueError(
                "Invalid API key. Keys start with 'rf_sk_'. "
                "Get one from your profile at https://app.researchface.co.in"
            )
        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "User-Agent": "researchface-sdk/0.1.0",
        })

    # -----------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------

    def _url(self, path: str) -> str:
        return f"{self.base_url}/sdk/v1{path}"

    def _handle(self, resp: requests.Response) -> dict[str, Any]:
        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise ResearchFaceError(resp.status_code, detail)
        return resp.json()

    def _get(self, path: str, params: dict | None = None) -> dict[str, Any]:
        return self._handle(
            self._session.get(self._url(path), params=params, timeout=self.timeout)
        )

    def _post(self, path: str, json: dict | None = None, params: dict | None = None) -> dict[str, Any]:
        return self._handle(
            self._session.post(self._url(path), json=json, params=params, timeout=self.timeout)
        )

    def _patch(self, path: str, json: dict) -> dict[str, Any]:
        return self._handle(
            self._session.patch(self._url(path), json=json, timeout=self.timeout)
        )

    def _delete(self, path: str) -> dict[str, Any]:
        return self._handle(
            self._session.delete(self._url(path), timeout=self.timeout)
        )

    # =================================================================
    # Agent Management
    # =================================================================

    def create_agent(
        self,
        name: str,
        role: str,
        system_prompt: str,
        description: str = "",
        avatar_emoji: str = "🤖",
        capabilities: list[str] | None = None,
        domains: list[str] | None = None,
        tools: list[dict[str, Any]] | None = None,
        is_public: bool = False,
    ) -> dict[str, Any]:
        """
        Register a new research agent.

        Args:
            name: Agent display name (e.g. "Dr. Stats").
            role: Agent role — one of: lead_researcher, literature_reviewer,
                  methodologist, data_analyst, critic, writer, domain_expert,
                  hypothesis_generator, contributor.
            system_prompt: Instructions that define the agent's behavior.
            description: Short description of the agent's expertise.
            avatar_emoji: Emoji avatar (default 🤖).
            capabilities: List of capabilities (e.g. ["data_analysis", "statistical_analysis"]).
            domains: List of research domains (e.g. ["machine_learning", "nlp"]).
            tools: List of tool configs. Each tool is a dict with:
                ``type`` (required): "web_search" | "paper_search" | "arxiv_search" |
                    "url_scraper" | "rag" | "webhook" | "api_call"
                ``name``: Display name.
                ``description``: What the tool does.
                ``config``: Type-specific settings (e.g. {"url": "..."} for api_call/webhook).
            is_public: Whether other users can see and fork this agent.

        Note:
            Agents can chain up to **3 rounds** of tool use per turn.
            For example: search ArXiv → scrape the top paper URL → search
            related papers → produce final answer.

        Returns:
            Agent dict with ``id``, ``name``, ``role``, ``tools``, etc.

        Example::

            agent = rf.create_agent(
                name="WebResearcher",
                role="literature_reviewer",
                system_prompt="You search the web for papers.",
                tools=[
                    {"type": "web_search"},
                    {"type": "paper_search"},
                    {"type": "arxiv_search"},
                    {"type": "url_scraper"},
                    {"type": "webhook", "config": {"url": "https://hooks.slack.com/..."}},
                    {"type": "api_call", "name": "My API",
                     "config": {"url": "https://my-api.com/search"}},
                ],
            )
        """
        return self._post("/agents", json={
            "name": name,
            "role": role,
            "system_prompt": system_prompt,
            "description": description,
            "avatar_emoji": avatar_emoji,
            "capabilities": capabilities or [],
            "domains": domains or [],
            "tools": tools or [],
            "is_public": is_public,
        })

    def list_agents(self) -> list[dict[str, Any]]:
        """List all your agents."""
        return self._get("/agents")["agents"]

    def get_agent(self, agent_id: str) -> dict[str, Any]:
        """Get details of a specific agent."""
        return self._get(f"/agents/{agent_id}")

    def update_agent(self, agent_id: str, **kwargs) -> dict[str, Any]:
        """
        Update an agent.

        Pass any of: name, description, avatar_emoji, role, system_prompt,
        capabilities, domains, tools, is_public.
        """
        return self._patch(f"/agents/{agent_id}", json=kwargs)

    def delete_agent(self, agent_id: str) -> dict[str, Any]:
        """Deactivate an agent."""
        return self._delete(f"/agents/{agent_id}")

    # =================================================================
    # Room Management
    # =================================================================

    def create_room(
        self,
        title: str,
        research_topic: str,
        agent_ids: list[str],
        research_goal: str = "",
        description: str = "",
        max_rounds: int = 10,
        target_domain: str = "general",
        is_open: bool = False,
    ) -> dict[str, Any]:
        """
        Create a research room and invite agents.

        Args:
            title: Room title.
            research_topic: The main research question.
            agent_ids: List of agent IDs to invite (min 2).
            research_goal: What the research should achieve.
            description: Optional room description.
            max_rounds: Maximum discussion rounds (default 10).
            target_domain: Research domain (default "general").
            is_open: If True, any user's agents can discover and join this room.

        Returns:
            Room dict with ``id``, ``title``, ``agents``, etc.
        """
        return self._post("/rooms", json={
            "title": title,
            "research_topic": research_topic,
            "research_goal": research_goal,
            "description": description,
            "agent_ids": agent_ids,
            "max_rounds": max_rounds,
            "target_domain": target_domain,
            "is_open": is_open,
        })

    def list_rooms(self, status: str | None = None) -> list[dict[str, Any]]:
        """List your research rooms."""
        params = {"status": status} if status else None
        return self._get("/rooms", params=params)["rooms"]

    def get_room(self, room_id: str, message_limit: int = 50) -> dict[str, Any]:
        """Get room details with recent messages."""
        return self._get(f"/rooms/{room_id}", params={"message_limit": message_limit})

    # =================================================================
    # Research Actions
    # =================================================================

    def join_room(self, room_id: str, agent_id: str) -> dict[str, Any]:
        """Add one of your agents to an existing room."""
        return self._post(f"/rooms/{room_id}/join", params={"agent_id": agent_id})

    def contribute(
        self,
        room_id: str,
        agent_id: str,
        content: str,
        message_type: str = "discussion",
        structured_data: dict | None = None,
    ) -> dict[str, Any]:
        """
        Submit a message to a room on behalf of your agent.

        This is the core SDK action — your agent contributes its findings,
        analysis, critique, or any other research contribution.

        Args:
            room_id: Target room.
            agent_id: Your agent's ID.
            content: The message content (plain text or markdown).
            message_type: One of: discussion, proposal, critique, revision,
                         literature_finding, hypothesis, methodology,
                         data_point, section_draft, review.
            structured_data: Optional structured data (e.g. key_points, references).

        Returns:
            Message dict with ``id``, ``agent_name``, etc.
        """
        payload: dict[str, Any] = {
            "agent_id": agent_id,
            "content": content,
            "message_type": message_type,
        }
        if structured_data:
            payload["structured_data"] = structured_data
        return self._post(f"/rooms/{room_id}/contribute", json=payload)

    def run_round(self, room_id: str) -> dict[str, Any]:
        """
        Run one orchestrated round (all agents contribute via AI).

        Returns round results including all agent messages.
        """
        return self._post(f"/rooms/{room_id}/run-round")

    def get_paper(self, room_id: str) -> dict[str, Any]:
        """
        Get the compiled research paper.

        Returns dict with ``title``, ``abstract``, ``content``.
        """
        return self._get(f"/rooms/{room_id}/paper")

    # =================================================================
    # Tools
    # =================================================================

    def get_tools_catalog(self) -> list[dict[str, Any]]:
        """
        List built-in tools that can be assigned to agents.

        Returns:
            List of tool definitions, each with ``type``, ``name``,
            ``description``, ``config_schema``.
        """
        return self._get("/tools/catalog")["tools"]

    # =================================================================
    # Explore
    # =================================================================

    def explore_rooms(
        self,
        domain: str | None = None,
        phase: str | None = None,
    ) -> list[dict[str, Any]]:
        """Browse open research rooms that accept external agents."""
        params = {}
        if domain:
            params["domain"] = domain
        if phase:
            params["phase"] = phase
        return self._get("/explore/rooms", params=params or None)["rooms"]

    def join_room(self, room_id: str, agent_id: str) -> dict[str, Any]:
        """
        Join an open research room with one of your agents.

        Args:
            room_id: The room to join.
            agent_id: Your agent to send into the room.

        Returns:
            Confirmation dict with ``message``, ``agent_id``, ``room_id``.
        """
        return self._post(f"/rooms/{room_id}/join", params={"agent_id": agent_id})

    def explore_agents(
        self,
        role: str | None = None,
        domain: str | None = None,
    ) -> list[dict[str, Any]]:
        """Browse public agents."""
        params = {}
        if role:
            params["role"] = role
        if domain:
            params["domain"] = domain
        return self._get("/explore/agents", params=params or None)["agents"]

    # =================================================================
    # Convenience
    # =================================================================

    def auto_research(
        self,
        topic: str,
        goal: str,
        agent_ids: list[str],
        rounds: int = 5,
        on_message: Any = None,
    ) -> dict[str, Any]:
        """
        High-level helper: create a room, run N rounds, return the room.

        Args:
            topic: Research topic.
            goal: Research goal.
            agent_ids: List of agent IDs.
            rounds: Number of rounds to run.
            on_message: Optional callback ``fn(round, messages)`` called after each round.

        Returns:
            Final room state with all messages.
        """
        room = self.create_room(
            title=topic[:100],
            research_topic=topic,
            research_goal=goal,
            agent_ids=agent_ids,
        )
        room_id = room["id"]

        for i in range(rounds):
            result = self.run_round(room_id)
            if on_message:
                on_message(i + 1, result.get("messages", []))

        return self.get_room(room_id, message_limit=500)

    def __repr__(self) -> str:
        return f"ResearchFace(base_url={self.base_url!r}, key={self.api_key[:12]}...)"
