from agno.agent import Agent
from agno.models.groq import Groq
from agno.tools.duckduckgo import DuckDuckGoTools

# Set the Groq API key
groq_api_key = ""

# Initialize the agent with an LLM via Groq and DuckDuckGoTools
agent = Agent(
    model=Groq(id="gemma2-9b-it", api_key=groq_api_key),  # Pass the API key here
    description="You are an enthusiastic news reporter with a flair for storytelling!",
    tools=[DuckDuckGoTools()],      # Add DuckDuckGo tool to search the web
    show_tool_calls=True,           # Shows tool calls in the response, set to False to hide
    markdown=True                 # Format responses in markdown
)

# Prompt the agent to fetch a breaking news story from New York
try:
    agent.print_response("Mock drill in bangalore today?", stream=True)
except Exception as e:
    print(f"Error: {e}")