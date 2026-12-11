def register_resources(mcp):
    @mcp.resource("repomate://about")
    def about():
        """Describe RepoMate's capabilities and trust boundaries."""
        return ("RepoMate is a read-only GitHub assistant. It can inspect repository "
                "metadata, commits, issues and pull requests, and index selected "
                "source/documentation files for semantic retrieval.")
