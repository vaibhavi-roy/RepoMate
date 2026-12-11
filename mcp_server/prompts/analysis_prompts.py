def register_prompts(mcp):
    @mcp.prompt
    def repository_review(owner: str, repo: str) -> str:
        """Create a reusable prompt for reviewing repository health."""
        return (f"Review {owner}/{repo}. Use RepoMate tools to inspect metadata, "
                "recent commits, issues and pull requests. Summarize findings, risks "
                "and actionable improvements. Do not claim to inspect unavailable data.")

    @mcp.prompt
    def explain_codebase(owner: str, repo: str, question: str) -> str:
        """Create a reusable prompt for repository Q&A."""
        return (f"Use ask_repository_question for {owner}/{repo} to answer: {question}. "
                "Cite file paths and line ranges. State clearly when context is insufficient.")
