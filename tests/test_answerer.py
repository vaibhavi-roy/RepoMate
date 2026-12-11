from llm import answerer


def test_answer_question_includes_path_and_line_range(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, host):
            captured["host"] = host

        def chat(self, model, messages):
            captured["model"] = model
            captured["messages"] = messages
            return {"message": {"content": "The answer is grounded."}}

    monkeypatch.setattr(answerer.ollama, "Client", FakeClient)

    result = answerer.answer_question(
        "Where is the setting defined?",
        [{"text": "setting = True", "source": "config.py",
          "start_line": 8, "end_line": 8}],
    )

    assert result == "The answer is grounded."
    assert "config.py:8-8" in captured["messages"][1]["content"]
    assert "Do not invent files, APIs, behavior, counts, or configuration." in captured["messages"][0]["content"]