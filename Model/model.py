# Import the required modules
import ollama as ol
import json
import ast

result_schema = {
    "title": "",
    "snippet": "",   # short text summary if available
    "content": {},   # main content (dict if possible, string otherwise)
}

def normalize_result(item):
    content = item.get("response", "")
    
    # Convert stringified JSON to dict if possible
    if isinstance(content, str) and content.startswith("{"):
        try:
            content = ast.literal_eval(content)
        except Exception:
            content = {"text": content}  # fallback

    # Always return a consistent dict
    return {
        "title": item.get("title", ""),
        "snippet": item.get("snippet", "") or item.get("summary", "") or "",
        "content": content,
    }


# method to query the model 
def query_model(prompt) -> dict:
    # try 
    try:
        print("Querying the model with prompt:", prompt)

        # Invoke the ollama client 
        ol_client = ol.Client("http://localhost:11434")

        print("Generating response from Ollama model...")

        # Generate the response from Ollama
        response = ol_client.generate(
            model="gpt-oss:20b",
            prompt=prompt,
            stream=False  
        )
        
        results = normalize_result(response)

        return results

    # except 
    except Exception as e:
        # print the error message
        print(f"An error occurred in query_model in model module: {e}")
        # return the error message
        return f"An error occurred in query_model in model module: {e}"