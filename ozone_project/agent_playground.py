# Playground

# https://github.com/agno-agi/agno?tab=readme-ov-file#performance
# image agent image classification, object detection, or generating text descriptions of 
# images: https://github.com/agno-agi/agno/blob/main/cookbook/getting_started/10_image_agent.py
# https://docs.agno.com/get-started/playground

from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.playground import Playground, serve_playground_app
from agno.storage.agent.sqlite import SqliteAgentStorage
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.tools.yfinance import YFinanceTools
from agno.models.groq import Groq
from agno.playground import Playground, serve_playground_app

# import os
# from dotenv import load_dotenv

'''
The Playground Interface in Agno is not an app but rather a web UI that is provided by Agno for interacting with and testing your 
AI agents. It's a web-based interface where you can interact with, manipulate, and test your AI agents.

                        code in multiagents.py      code in playground.py
                        ----------------------      ----------------------
Storage:	            None	                    SQLite database
Playground Interface:	No	                        Yes
Use Case:	            Programmatic interaction	Web-based interaction
=======================================================================================================================================
The agents are configured to store their conversation history in a SQLite database and are exposed via a Playground web interface 
for interactive use.
add_history_to_messages: Includes conversation history in the agent's messages.
num_history_responses: Limits the number of historical responses included in the messages to 5.
markdown: Formats responses using markdown.
app: Initializes a Playground web interface with the two agents (web_agent and finance_agent).
if __name__ == "__main__": Starts the Playground web application with hot-reloading enabled.
===================================================================================================================
Steps to run the code:
Goto https://app.agno.com/
Click on playground
Goto endpoint> select add endpoint> enter http://localhost:7777 > click save> now select this created endpoint from 'endpoint' dropdown 
and start chatting
'''

# load_dotenv()
# os.environ["OPENAI_API_KEY"]=os.getenv("OPENAI_API_KEY")

groq_api_key = ""


agent_storage: str = "tmp/agents.db"

web_agent = Agent(
    name="Web Agent",
    model=Groq(id="llama-3.3-70b-versatile", api_key=groq_api_key),
    tools=[DuckDuckGoTools()],
    instructions=["Always include sources"],
    # Store the agent sessions in a sqlite database
    storage=SqliteAgentStorage(table_name="web_agent", db_file=agent_storage),
    # Adds the current date and time to the instructions
    add_datetime_to_instructions=True,
    # Adds the history of the conversation to the messages
    add_history_to_messages=True,
    # Number of history responses to add to the messages
    num_history_responses=5,
    # Adds markdown formatting to the messages
    markdown=True,
)

finance_agent = Agent(
    name="Finance Agent",
    model=Groq(id="llama-3.3-70b-versatile", api_key=groq_api_key),
    tools=[YFinanceTools(stock_price=True, analyst_recommendations=True, company_info=True, company_news=True)],
    instructions=["Always use tables to display data"],
    storage=SqliteAgentStorage(table_name="finance_agent", db_file=agent_storage),
    add_datetime_to_instructions=True,
    add_history_to_messages=True,
    num_history_responses=5,
    markdown=True,
)

app = Playground(agents=[web_agent, finance_agent]).get_app()

if __name__ == "__main__":
    serve_playground_app("playground:app", reload=True)