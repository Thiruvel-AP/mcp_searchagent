# import the required modules
import json
from Model.model import query_model as get_model_response 
from app import mcp
from MCPTools.SearchTool import search_web
from MCPTools.DBTool import post

# define the planner method in mcp
@mcp.tool()
async def planner_service(task: str):
    # try 
    try:

        print("MCP Client initialized for Planner Service.")

        # Make the task more precise
        precise_task_prompt = task_extraction_precision(task=task)

        # Get the precise task from the model
        precise_task_response = get_model_response(precise_task_prompt)

        # Extract the precise task
        precise_task = precise_task_response.get("content", "").strip()

        # Check if the task is valid
        if precise_task == "INVALID TASK" or not precise_task:
            raise Exception("The provided task is not valid or understandable.")

        # Invoke the search web tool with the given task
        response : dict = search_web(precise_task)

        results = []

        if isinstance(response, dict):
            results = response.get("results", [])
        else:
            results = response

        if not results:
            raise Exception("No results found from web search.")
       
        # Prompt for the model 
        prompt = planner_service_prompt(task=task, results=json.dumps(results))

        # Store the model response in results
        results =  get_model_response(prompt)

        if results is None:
            raise Exception("No response from the model.")
        
        # Log the task and response to the database
        log_prompt = log_task_query(task=task, response=json.dumps(results))

        print(log_prompt)

        # Get the log query from the model
        log_query_response = get_model_response(log_prompt)

        # check the model response
        log_query = log_query_response.get("content", "").strip()

        if log_query:
            # Post the log query to the database
            log_response = await post(log_query)

            if "errors" in log_response:
                print(f"Failed to log the task: {log_response['errors']}")
            else:
                print("Task logged successfully.")
        
        # Return the parsed JSON results
        return [results.get("content", {}), log_response]

    # exception
    except Exception as e:
        # print the error message
        print(f"An error occurred in planner service -> PlannerService module: {e}")
        # return the error message
        return f"An error occurred in planner service -> PlannerService module: {e}"
    

# Method for the MCP prompt 
@mcp.prompt()
def planner_service_prompt(task: str, results : str) -> str:
    """Prompt: summarise web search and give suggestions in JSON."""
    return f"""
        You are an intelligent planner AI.
        I searched the web for: "{task}".
        Here are the results (JSON): {results}
        Based on this info, summarize key findings and make useful suggestions.
        Please answer strictly in JSON format and don't add any UTF-8 characters which may break parsing.
        """

@mcp.prompt()
def task_extraction_precision(task: str) -> str:
    """Prompt: check if the task is valid."""
    return f"""
        You are an intelligent AI.
        I have a task: "{task}".
        Make this task more precise and clear.
        Please answer strictly in text format and don't add any UTF-8 characters which may break parsing
        if the prompt is already precise, return it as is, but make sure to remove any special characters.
        In any case, if the task is not valid or not understandable, return "INVALID TASK".
        """

@mcp.prompt()
def log_task_query(task: str, response: str) -> str:
    """Prompt: log the task query."""
    sample_query_block = """
        sample query for the reference: 
        mutation AddUserTaskLog {
            createUserTaskLog(data: {
                task: "sample task5",
                llm_output: "sample output2"
            }) 
            {
                id
                task
                llm_output
            } 
        """
    
    mainPrompt = f"""
        You are an intelligent AI.
        I have a task: "{task}" and a response: "{response}".
        Using this information, create a GraphQL POST mutation that logs this task into the database.

        Schema information:
        Table name: user_task_log_table
        Columns:
        - id (auto-generated integer)
        - task (string)
        - llm_output (string)

        Return only:
        - The GraphQL mutation in plain text
        - ASCII characters only
        - No Unicode, no emojis, no comments
        """

    return mainPrompt + sample_query_block
           