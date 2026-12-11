import base64
import httpx
from urllib.parse import parse_qs, urlparse
from config.settings import get_settings

class GitHubAPIError(Exception):
    pass


def _last_page_number(link_header: str) -> int | None:
    for link in link_header.split(","):
        parts = [part.strip() for part in link.split(";")]
        relation = next(
            (part[4:].strip('"') for part in parts[1:] if part.startswith("rel=")),
            "",
        )
        if "last" not in relation.split():
            continue

        url = parts[0].strip("<>")
        page = parse_qs(urlparse(url).query).get("page", [None])[0]
        if page is not None and page.isdigit():
            return int(page)
    return None


class GitHubClient:
    def __init__(self):
        settings = get_settings()
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self.client = httpx.AsyncClient(
            base_url=settings.github_api_base,
            headers=headers,
            timeout=30.0,
            verify=True,
        )

    async def close(self):
        await self.client.aclose()

    async def _get_response(self, path: str, params: dict | None = None):
        response = await self.client.get(path, params=params)
        if response.status_code == 401:
            raise GitHubAPIError("GitHub authentication failed. Check GITHUB_TOKEN.")
        if response.status_code == 403:
            raise GitHubAPIError("GitHub denied the request or the API rate limit was reached.")
        if response.status_code == 404:
            raise GitHubAPIError(
                f"GitHub resource not found: {path}. Check the owner, repository, and "
                "pull request number. If the repository is private, set GITHUB_TOKEN "
                "to a token with access and restart the MCP server."
            )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise GitHubAPIError(f"GitHub API error: HTTP {exc.response.status_code}") from exc
        return response

    async def _get(self, path: str, params: dict | None = None):
        response = await self._get_response(path, params)
        return response.json()

    async def list_repositories(self, per_page=30):
        return await self._get("/user/repos", {"sort": "updated", "per_page": min(per_page, 100)})

    async def get_repository(self, owner, repo):
        return await self._get(f"/repos/{owner}/{repo}")

    async def get_commits(self, owner, repo, per_page=5):
        return await self._get(f"/repos/{owner}/{repo}/commits", {"per_page": min(per_page, 100)})

    async def get_commit_count(self, owner, repo):
        response = await self._get_response(
            f"/repos/{owner}/{repo}/commits",
            {"per_page": 1},
        )
        rows = response.json()
        return _last_page_number(response.headers.get("Link", "")) or len(rows)

    async def get_issues(self, owner, repo, per_page=30):
        return await self._get(f"/repos/{owner}/{repo}/issues", {"state": "open", "per_page": min(per_page, 100)})

    async def search_repositories(self, query, per_page=10):
        return await self._get("/search/repositories", {"q": query, "per_page": min(per_page, 100)})

    async def list_pull_requests(self, owner, repo, per_page=20):
        return await self._get(f"/repos/{owner}/{repo}/pulls", {"state": "open", "per_page": min(per_page, 100)})

    async def get_open_pull_request_count(self, owner, repo):
        response = await self._get_response(
            f"/repos/{owner}/{repo}/pulls",
            {"state": "open", "per_page": 1},
        )
        rows = response.json()
        return _last_page_number(response.headers.get("Link", "")) or len(rows)

    async def get_pull_request(self, owner, repo, number):
        return await self._get(f"/repos/{owner}/{repo}/pulls/{number}")

    async def get_pull_request_files(self, owner, repo, number):
        return await self._get(f"/repos/{owner}/{repo}/pulls/{number}/files", {"per_page": 100})

    async def get_readme(self, owner, repo):
        data = await self._get(f"/repos/{owner}/{repo}/readme")
        content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        return {"path": data["path"], "content": content, "html_url": data["html_url"]}

    async def get_repository_tree(self, owner, repo):
        repository = await self.get_repository(owner, repo)
        branch = repository.get("default_branch", "main")
        result = await self._get(f"/repos/{owner}/{repo}/git/trees/{branch}", {"recursive": "1"})
        return result.get("tree", [])

    async def get_file_content(self, owner, repo, path):
        data = await self._get(f"/repos/{owner}/{repo}/contents/{path}")
        if isinstance(data, list) or data.get("type") != "file":
            return None
        if data.get("size", 0) > get_settings().max_file_bytes:
            return None
        if data.get("encoding") != "base64":
            return None
        return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
