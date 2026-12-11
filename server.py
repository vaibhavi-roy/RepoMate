from fastmcp import FastMCP
from mcp_server.tools import register_tools
from mcp_server.resources.repository_resources import register_resources
from mcp_server.prompts.analysis_prompts import register_prompts

mcp = FastMCP("RepoMate")
register_tools(mcp)
register_resources(mcp)
register_prompts(mcp)

if __name__ == "__main__":
    mcp.run()
