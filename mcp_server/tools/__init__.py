from mcp_server.tools.github_tools import register_github_tools
from mcp_server.tools.rag_tools import register_rag_tools

def register_tools(mcp):
    register_github_tools(mcp)
    register_rag_tools(mcp)
