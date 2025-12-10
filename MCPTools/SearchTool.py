# Import the required modules
from app import mcp
from tavily import TavilyClient
import ast
from dotenv import load_dotenv
import os


# Load .env file once when server starts
load_dotenv()

@mcp.resource(
    uri="resource://tavily/config",
    name="tavily-config",
    description="Tavily search API configuration"
)
def tavily_config():
    """Provide Tavily API key securely as a server-side resource."""
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise ValueError("TAVILY_API_KEY not found in environment variables.")
    
    # Return the key (used internally by tools or prompts)
    # NOTE: Do not expose this directly to clients.
    return {"api_key": key}

result_schema = {
    "title": "",
    "url": "",
    "snippet": "",   # short text summary if available
    "content": {},   # main content (dict if possible, string otherwise)
    "value": 0.0
}

def normalize_result(item):
    content = item.get("content", "")
    
    # Convert stringified JSON to dict if possible
    if isinstance(content, str) and content.startswith("{"):
        try:
            content = ast.literal_eval(content)
        except Exception:
            content = {"text": content}  # fallback

    # Always return a consistent dict
    return {
        "title": item.get("title", ""),
        "url": item.get("url", ""),
        "snippet": item.get("snippet", "") or item.get("summary", "") or "",
        "content": content,
        "score": item.get("score", 0.0)
    }


# Define the tool in mcp 
@mcp.tool()
def search_web(query: str) -> dict:
    # try
    try:
        print("Searching the web with query:", query)
        
        from MCPTools.SearchTool import tavily_config 

        tarvily_key = tavily_config()

        # Initialize client
        client = TavilyClient(api_key= tarvily_key["api_key"])

        # Make a GET request to the API in json format
        response = client.search(query=query, num_results=3)

        # Final Results as list in results 
        results = [normalize_result(item) for item in response.get("results", [])]  

        # return the results
        return {"results": results}

    # except
    except Exception as e:
        # print the error message
        print(f"An error occurred in search web -> seach tool module: {e}")
        # return the error message 
        return f"An error occurred in search web -> seach tool module: {e}"


