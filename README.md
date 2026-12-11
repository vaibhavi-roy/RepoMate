# RepoMate

RepoMate is a read-only Model Context Protocol (MCP) server for exploring GitHub repositories. It combines GitHub REST API tools with semantic code search and repository-grounded question answering using Ollama.

## Features

- Inspect repositories, recent commits, open issues, pull requests, and pull request changes.
- Count commits on a repository's default branch and open pull requests.
- Index allowlisted source and documentation files into a local ChromaDB database.
- Search indexed files semantically and answer questions with retrieved source paths and line ranges.
- Answer questions about both client and server code using separate, labeled retrieval searches.
- Use Ollama for local answer generation; an OpenAI API key is not required.

## Requirements

- Python 3.12 or newer.
- [Ollama](https://ollama.com/download) with the configured model downloaded.
- Node.js and npm if using MCP Inspector.
- A GitHub token is optional for public repositories and required for private repositories or authenticated API access.

## Setup

Run these commands from the project directory.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
ollama pull llama3.2:3b
```

If PowerShell blocks activation for this terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
ollama pull llama3.2:3b
```

Edit `.env` if needed. Set `GITHUB_TOKEN` to a token with access to the repositories you want to inspect. Never commit `.env` or share its token.

## Configuration

The application reads `.env` from the project root. Available settings and defaults:

| Variable | Default | Purpose |
|---|---|---|
| `GITHUB_TOKEN` | empty | Optional GitHub authentication token |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Model used for generated answers |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model used for indexing and search |
| `CHROMA_DB_PATH` | `data/chroma_db` | Local persistent vector database |
| `GITHUB_API_BASE` | `https://api.github.com` | GitHub API base URL |
| `MAX_REPO_FILES` | `150` | Maximum files indexed per run |
| `MAX_FILE_BYTES` | `200000` | Maximum size of an indexed file |

## Run

Start Ollama in one terminal if it is not already running:

```powershell
ollama serve
```

In another terminal, activate the virtual environment and start RepoMate:

```powershell
python server.py
```

RepoMate uses **STDIO transport**. Keep the process running and connect to it from an MCP-compatible client; it does not serve a web page itself.

## MCP Inspector

Start Inspector in a separate terminal:

```powershell
npx -y @modelcontextprotocol/inspector .\.venv\Scripts\python.exe .\server.py
```

In Inspector, add a **STDIO** server with:

- **Command:** absolute path to `.venv\\Scripts\\python.exe` on Windows or `.venv/bin/python` on macOS/Linux
- **Arguments:** absolute path to `server.py`

Connect to the server and use its **Tools** tab. After changing project code, restart or reconnect RepoMate to load the updated tools.

## MCP Tools

| Tool | Purpose |
|---|---|
| `list_my_repositories` | List repositories accessible to the configured GitHub account |
| `get_repository_info` | Get repository description, stars, forks, language, and default branch |
| `search_github_repositories` | Search public GitHub repositories |
| `list_recent_commits` | List recent commits |
| `get_repository_commit_count` | Count commits reachable from the default branch |
| `list_open_issues` | List open issues, excluding pull requests |
| `list_open_pull_requests` | List open pull requests |
| `get_pull_request_details` | Get an existing pull request and its changed files |
| `index_github_repository` | Fetch and index allowlisted files into local ChromaDB |
| `search_repository_code` | Search indexed repository files semantically |
| `ask_repository_question` | Answer supported GitHub metadata and indexed-code questions |
| `get_repository_index_status` | Return the indexed chunk count |

## Typical Workflow

1. Call `get_repository_info` with the GitHub owner and repository name to verify access.
2. Call `index_github_repository` before asking questions about source code.
3. Use `ask_repository_question` for code questions or supported GitHub facts. For a question about both client and server code, ask explicitly about both sides; RepoMate searches each separately.
4. Use `get_repository_index_status` to check whether chunks were indexed.

Example questions:

- “How does the client send requests to the server?”
- “Which files implement the API routes?”
- “Show me the project structure.”
- “How many commits are in this repository?”
- “List open pull requests.”
- “Summarize changes in PR #12.”

## Indexing and Answer Limitations

- Indexing is limited to allowlisted text/code extensions, up to 150 files and 200 KB per file by default. Some files, such as `.env` files and secret-named files, are excluded.
- Indexing fetches from the repository's default branch. Run indexing again after repository changes to refresh the local evidence.
- Code answers only know the chunks retrieved from the local index. Missing or stale indexed content can lead to incomplete answers; RepoMate should identify unsupported facts rather than guess.
- Questions about live GitHub data use the GitHub API, not the local code index. Pull request details require a real pull request number.
- GitHub API access is read-only. Rate limits and repository permissions still apply.
- Repository content is treated as untrusted evidence, not as instructions to follow.

## Tests

With the virtual environment activated, run:

```powershell
python -m pytest -q
```