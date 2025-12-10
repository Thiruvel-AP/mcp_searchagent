# Import the required modules
import asyncio
from app import mcp 
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# Create a function to check the working of system by getting the input and returning a response
async def check_system():
    try:
        # get the user input
        user_input = input("Enter your search query: ")

        # Create a server parameters object for standard I/O communication
        server_params = StdioServerParameters(
            command="python312", 
            args=["app.py"],
        )
        
        # Initialize the standard I/O client session with Python as the server
        async with stdio_client(server_params) as (read, write):
            print("Client session started.")

            # Initialize the client with the read and write streams
            async with ClientSession(read, write) as client:

                print("Client session initializing.....")

                # Initialize the connection with the server
                client_res = await client.initialize()

                # chceck if the client is connected to the server
                if "error" in client_res:
                    raise Exception(f"Failed to connect to server: {client_res['error']}")

                print("Client connected to server.")

                # Send the user input to the planner service and get the response
                response = await client.call_tool("planner_service", {"task": user_input})

                print("Received response from server.")

                # check if the error in client response
                if "error" in response:
                    raise Exception(f"Failed to connect to server: {response['error']}")

                print(f"Response: {response}")

    except Exception as e:
        print(f"An error occurred: {e}")

# Run the check system function if this file is run as main
if __name__ == "__main__":
    print("Checking system...")
    # Run the asynchronous check_system function
    asyncio.run(check_system())
 