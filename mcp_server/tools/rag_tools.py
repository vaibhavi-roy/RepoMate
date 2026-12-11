import re

from rag.indexer import index_repository
from rag.vector_store import VectorStore
from llm.answerer import answer_question
from services.github_services import (
    commit_count,
    commits,
    issues,
    open_pull_request_count,
    pull_request_details,
    pull_requests,
    repository_files,
    repository_info,
)


def question_intent(question: str) -> tuple[str, int | None] | None:
    normalized = question.casefold()
    pr_number = re.search(r"\b(?:pull\s*request|pr)\s*#?\s*(\d+)\b", normalized)
    if pr_number and any(word in normalized for word in ("detail", "change", "file", "show", "describe")):
        return "pull_request_details", int(pr_number.group(1))

    count_phrases = ("how many", "count", "number of", "total")
    asks_count = any(phrase in normalized for phrase in count_phrases)
    if "commit" in normalized and asks_count:
        return "commit_count", None

    if "commit" in normalized and any(word in normalized for word in ("recent", "latest", "last", "history", "list", "show")):
        return "recent_commits", None

    if "pull request" in normalized or re.search(r"\bprs?\b", normalized):
        if asks_count:
            return "pull_request_count", None
        if any(word in normalized for word in ("list", "show", "open", "recent", "latest")):
            return "pull_requests", None

    if "issue" in normalized and any(word in normalized for word in ("list", "show", "open", "recent", "latest")):
        return "issues", None

    repo_facts = (
        "repository info", "repo info", "repository metadata", "repo metadata",
        "stars", "forks", "language", "default branch", "description",
        "repository url", "repo url", "when was this repository created",
        "when was this repo created", "last updated", "last pushed",
    )
    if any(fact in normalized for fact in repo_facts):
        return "repository_info", None

    if any(phrase in normalized for phrase in (
        "file structure", "directory structure", "project structure",
        "list files", "show files", "what files", "what folders",
        "repository tree", "repo tree", "how is this repository organized",
    )):
        return "repository_files", None

    return None


def build_retrieval_queries(question: str) -> list[tuple[str, str]]:
    normalized = question.casefold()
    asks_about_client = bool(re.search(r"\b(client|frontend|front-end|browser|ui)\b", normalized))
    asks_about_server = bool(re.search(r"\b(server|backend|back-end|api)\b", normalized))
    if asks_about_client and asks_about_server:
        return [
            ("client", f"{question}\nClient-side frontend browser application implementation, components, requests, and configuration."),
            ("server", f"{question}\nServer-side backend API routes, handlers, middleware, and configuration."),
        ]
    return [("repository", question)]


def format_metadata_answer(intent: str, data, owner: str, repo: str) -> str:
    if intent == "commit_count":
        return f"{owner}/{repo} has {data} commits reachable from its default branch."

    if intent == "pull_request_count":
        return f"{owner}/{repo} has {data} open pull requests."

    if intent == "repository_info":
        description = data.get("description") or "No description provided."
        return (
            f"Repository: {data['name']}\n"
            f"Description: {description}\n"
            f"Language: {data.get('language') or 'Not specified'}\n"
            f"Stars: {data['stars']}\n"
            f"Forks: {data['forks']}\n"
            f"Open issues and pull requests: {data['open_issues']}\n"
            f"Default branch: {data['default_branch']}\n"
            f"Created: {data.get('created_at') or 'Unknown'}\n"
            f"Last updated: {data.get('updated_at') or 'Unknown'}\n"
            f"Last pushed: {data.get('pushed_at') or 'Unknown'}\n"
            f"URL: {data['url']}"
        )

    if intent == "repository_files":
        if not data:
            return f"No file tree entries were returned for {owner}/{repo}."
        limit = 100
        paths = "\n".join(
            f"- {item['path']}{'/' if item['type'] == 'tree' else ''}"
            for item in data[:limit]
        )
        remainder = f"\nShowing {limit} of {len(data)} entries." if len(data) > limit else ""
        return f"Repository structure for {owner}/{repo}:\n{paths}{remainder}"

    if intent == "recent_commits":
        if not data:
            return f"No commits were returned for {owner}/{repo}."
        return "Recent commits:\n" + "\n".join(
            f"- {row['sha']} {row['message'].splitlines()[0]} "
            f"({row.get('author') or 'unknown author'}, {row.get('date') or 'date unknown'})"
            for row in data
        )

    if intent in ("issues", "pull_requests"):
        label = "Open issues" if intent == "issues" else "Open pull requests"
        if not data:
            return f"There are no {label.casefold()} returned for {owner}/{repo}."
        return label + ":\n" + "\n".join(
            f"- #{row['number']} {row['title']} ({row['url']})"
            for row in data
        )

    if intent == "pull_request_details":
        files = data.get("changed_files", [])
        changed_files = "\n".join(
            f"- {item['filename']} ({item['status']}, +{item['additions']}/-{item['deletions']})"
            for item in files
        ) or "No changed files were returned."
        return (
            f"PR #{data['number']}: {data['title']} ({data['state']})\n"
            f"{data.get('body') or 'No description provided.'}\n"
            f"URL: {data['url']}\nChanged files:\n{changed_files}"
        )

    raise ValueError(f"Unsupported metadata answer intent: {intent}")


async def answer_metadata_question(owner: str, repo: str, intent: tuple[str, int | None]) -> str:
    kind, number = intent
    handlers = {
        "commit_count": lambda: commit_count(owner, repo),
        "pull_request_count": lambda: open_pull_request_count(owner, repo),
        "recent_commits": lambda: commits(owner, repo),
        "issues": lambda: issues(owner, repo),
        "pull_requests": lambda: pull_requests(owner, repo),
        "repository_info": lambda: repository_info(owner, repo),
        "pull_request_details": lambda: pull_request_details(owner, repo, number),
        "repository_files": lambda: repository_files(owner, repo),
    }
    data = await handlers[kind]()
    return format_metadata_answer(kind, data, owner, repo)

def register_rag_tools(mcp):
    @mcp.tool
    async def index_github_repository(owner: str, repo: str):
        """Index allowlisted text and source files from a GitHub repository into local ChromaDB."""
        return await index_repository(owner, repo)

    @mcp.tool
    def search_repository_code(owner: str, repo: str, query: str, top_k: int = 10):
        """Search an indexed repository semantically and return source locations."""
        matches = VectorStore().search(owner, repo, query, top_k)
        return {"matches": matches, "count": len(matches)}

    @mcp.tool
    async def ask_repository_question(owner: str, repo: str, question: str, top_k: int = 5):
        """Answer repository questions using indexed code and GitHub metadata."""
        intent = question_intent(question)
        if intent:
            return await answer_metadata_question(owner, repo, intent)

        matches = VectorStore().search_queries(
            owner, repo, build_retrieval_queries(question), top_k=max(top_k, 8)
        )
        if not matches:
            return "No indexed context found. Run index_github_repository first."
        return answer_question(question, matches)

    @mcp.tool
    def get_repository_index_status(owner: str, repo: str):
        """Return the number of indexed chunks for a repository."""
        count = VectorStore().count(owner, repo)
        return {"owner": owner, "repo": repo, "indexed_chunks": count}
