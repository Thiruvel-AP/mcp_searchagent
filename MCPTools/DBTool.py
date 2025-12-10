# import the necessary libraries
import requests
import json as js 
from dotenv import load_dotenv
import os

# load environment variables from .env file
load_dotenv()

# db url 
db_url = os.getenv("GRAPHQL_API_ENDPOINT")

# post method to interact with the database
async def post(query, variables=None):
    try:
        response = requests.post(
            db_url,
            json={"query": query, "variables": variables},
            headers={"Content-Type": "application/json"},
        )

        print("posted:", response.json())

        return response.json()

    except Exception as e:
        print(f"An error occurred: {e}")
        return {"error": str(e)}
    
# get method to interact with the database
def get(query, variables=None):
    try:
        response = requests.get(
            db_url,
            params={"query": query, "variables": js.dumps(variables) if variables else None},
            headers={"Content-Type": "application/json"},
        )

        return response.json()

    except Exception as e:
        print(f"An error occurred: {e}")
        return {"error": str(e)}