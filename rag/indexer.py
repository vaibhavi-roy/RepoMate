from pathlib import PurePosixPath
from config.settings import get_settings
from integrations.github_client import GitHubClient
from rag.chunker import chunk_text
from rag.vector_store import VectorStore

ALLOWED = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cpp", ".h",
           ".cs", ".go", ".rs", ".md", ".json", ".yml", ".yaml", ".toml",
           ".html", ".css", ".sql", ".sh"}
EXCLUDED = {"node_modules", "venv", ".venv", ".git", "dist", "build",
            "__pycache__", "vendor", "coverage"}

def should_index(path):
    p = PurePosixPath(path)
    if any(part in EXCLUDED for part in p.parts):
        return False
    if p.name.startswith(".env") or "secret" in p.name.lower():
        return False
    return p.suffix.lower() in ALLOWED

async def index_repository(owner, repo):
    settings = get_settings()
    github = GitHubClient()
    try:
        tree = await github.get_repository_tree(owner, repo)
        candidates = [x for x in tree if x.get("type") == "blob"
                      and should_index(x.get("path", ""))
                      and x.get("size", 0) <= settings.max_file_bytes]
        candidates = candidates[:settings.max_repo_files]
        chunks, indexed_files = [], 0
        for item in candidates:
            try:
                content = await github.get_file_content(owner, repo, item["path"])
            except Exception:
                continue
            if content:
                chunks.extend(chunk_text(content, item["path"]))
                indexed_files += 1
        stored = VectorStore().upsert_chunks(owner, repo, chunks)
        return {"owner": owner, "repo": repo, "files_indexed": indexed_files,
                "chunks_stored": stored,
                "note": "Only allowlisted text/code files were indexed. Check scope before indexing private repositories."}
    finally:
        await github.close()
