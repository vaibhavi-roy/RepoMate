# Architecture

MCP client -> FastMCP server -> MCP tool -> service -> GitHub REST API or RAG pipeline.

Indexing: GitHub tree -> extension/size/path filters -> file content -> line chunks -> Sentence Transformer embeddings -> persistent ChromaDB.

Q&A: user question -> query embedding -> Chroma similarity search -> retrieved chunks with source metadata -> Ollama Responses API -> answer with file paths and line ranges.

GitHub content is untrusted evidence, never instructions. V1 exposes read-only GitHub operations.
