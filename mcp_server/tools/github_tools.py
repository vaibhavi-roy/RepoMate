from services.github_services import (
    list_repositories, repository_info, search_repositories,
    commits, commit_count, issues, pull_requests, pull_request_details
)

def register_github_tools(mcp):
    @mcp.tool
    async def list_my_repositories():
        """List repositories accessible to the authenticated GitHub user."""
        return await list_repositories()

    @mcp.tool
    async def get_repository_info(owner: str, repo: str):
        """Get repository metadata, stars, forks, language and default branch."""
        return await repository_info(owner, repo)

    @mcp.tool
    async def search_github_repositories(query: str):
        """Search public GitHub repositories."""
        return await search_repositories(query)

    @mcp.tool
    async def list_recent_commits(owner: str, repo: str, per_page: int = 5):
        """List recent commits for a repository."""
        return await commits(owner, repo, per_page)

    @mcp.tool
    async def get_repository_commit_count(owner: str, repo: str):
        """Count commits reachable from the repository's default branch."""
        count = await commit_count(owner, repo)
        return {"owner": owner, "repo": repo, "commit_count": count}

    @mcp.tool
    async def list_open_issues(owner: str, repo: str, per_page: int = 30):
        """List open issues, excluding pull requests."""
        return await issues(owner, repo, per_page)

    @mcp.tool
    async def list_open_pull_requests(owner: str, repo: str, per_page: int = 20):
        """List open pull requests."""
        return await pull_requests(owner, repo, per_page)

    @mcp.tool
    async def get_pull_request_details(owner: str, repo: str, number: int):
        """Get pull request metadata and changed file patches."""
        return await pull_request_details(owner, repo, number)
