# Initialize the mcp app 
from mcp.server.fastmcp import FastMCP

# Create an MCP app as mcp
mcp = FastMCP("SearchAgent MCP App")

# Import the planner service to register the tool
from Services.PlannerService import *
from MCPTools.SearchTool import *

# Run the MCP app if this file is run as main
if __name__ == "__main__":
    # Run the MCP app
    mcp.run()