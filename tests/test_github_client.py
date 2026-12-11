from integrations.github_client import _last_page_number
from mcp_server.tools.rag_tools import (
    build_retrieval_queries,
    format_metadata_answer,
    question_intent,
)


def test_last_page_number_reads_github_pagination_link():
    link_header = (
        '<https://api.github.com/repos/example/project/commits?per_page=1&page=42>; '
        'rel="last"'
    )

    assert _last_page_number(link_header) == 42


def test_last_page_number_is_missing_for_single_page_results():
    assert _last_page_number("") is None


def test_commit_count_question_is_detected():
    assert question_intent("How many commits are in this repository?") == ("commit_count", None)


def test_regular_code_question_is_not_a_commit_count_question():
    assert question_intent("Where is the GitHub client initialized?") is None


def test_recent_commits_question_is_detected():
    assert question_intent("Show me the latest commits") == ("recent_commits", None)


def test_pull_request_count_question_is_detected():
    assert question_intent("How many open pull requests are there?") == ("pull_request_count", None)


def test_numbered_pull_request_details_question_is_detected():
    assert question_intent("Summarize changes in PR #12") == ("pull_request_details", 12)


def test_repository_structure_question_is_detected():
    assert question_intent("Show me the project structure") == ("repository_files", None)


def test_client_server_question_creates_separate_retrieval_queries():
    queries = build_retrieval_queries("Explain how the client and server communicate")

    assert [focus for focus, _ in queries] == ["client", "server"]
    assert "frontend" in queries[0][1]
    assert "backend API" in queries[1][1]


def test_client_only_question_uses_single_retrieval_query():
    queries = build_retrieval_queries("How does the client render the profile page?")

    assert len(queries) == 1
    assert queries[0][0] == "repository"


def test_repository_info_answer_discloses_combined_open_items_count():
    answer = format_metadata_answer(
        "repository_info",
        {"name": "owner/repo", "description": None, "language": "Python",
         "stars": 3, "forks": 1, "open_issues": 5,
         "default_branch": "main", "url": "https://github.com/owner/repo"},
        "owner", "repo",
    )

    assert "Open issues and pull requests: 5" in answer


def test_repository_file_answer_marks_directories():
    answer = format_metadata_answer(
        "repository_files",
        [{"path": "src", "type": "tree"}, {"path": "src/main.py", "type": "blob"}],
        "owner", "repo",
    )

    assert "src/" in answer
    assert "src/main.py" in answer