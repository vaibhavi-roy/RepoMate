from rag.indexer import should_index

def test_python_file_allowed():
    assert should_index("src/app.py")

def test_node_modules_excluded():
    assert not should_index("node_modules/lib/index.js")

def test_env_excluded():
    assert not should_index(".env")
