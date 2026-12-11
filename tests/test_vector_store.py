from rag.vector_store import VectorStore


def test_search_queries_deduplicates_and_preserves_focus(monkeypatch):
    store = VectorStore.__new__(VectorStore)
    calls = []

    def fake_search(owner, repo, query, top_k):
        calls.append(query)
        if "Client" in query:
            return [
                {"source": "client.js", "start_line": 1, "end_line": 10, "text": "client"},
                {"source": "shared.js", "start_line": 1, "end_line": 4, "text": "shared"},
            ]
        return [
            {"source": "server.py", "start_line": 2, "end_line": 12, "text": "server"},
            {"source": "shared.js", "start_line": 1, "end_line": 4, "text": "shared"},
        ]

    monkeypatch.setattr(store, "search", fake_search)

    matches = store.search_queries(
        "owner", "repo", [("client", "Client query"), ("server", "Server query")], top_k=10
    )

    assert calls == ["Client query", "Server query"]
    assert [(match["source"], match["retrieval_focus"]) for match in matches] == [
        ("client.js", "client"),
        ("shared.js", "client"),
        ("server.py", "server"),
    ]