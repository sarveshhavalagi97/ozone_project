import os
import streamlit as st
from agno.agent import Agent
from agno.tools.sql import SQLTools
from agno.models.groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Set API key
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    st.error("GROQ_API_KEY not found in environment variables")
    st.stop()

# MySQL config - Move these to environment variables in production!
mysql_config = {
    "host": os.getenv("MYSQL_HOST", "192.168.137.9"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "pwf"),
    "password": os.getenv("MYSQL_PASSWORD", "JqYVmy5uPTzG"),
    "database": os.getenv("MYSQL_DATABASE", "pwf")
}

db_url = f"mysql+mysqlconnector://{mysql_config['user']}:{mysql_config['password']}@{mysql_config['host']}:{mysql_config['port']}/{mysql_config['database']}"

system_message = """You are a SQL expert with complete knowledge of these tables:

=== SCHEMA DETAILS ===
1. order_details (
   id INT PRIMARY KEY,
   job_number VARCHAR(255),
   created_on DATE,
   site_location VARCHAR(255)
)

2. phase_details (
   id INT PRIMARY KEY,
   order_details INT FOREIGN KEY REFERENCES order_details(id),
   bld VARCHAR(10),
   phase VARCHAR(10)
)

3. part_mark (
   id INT PRIMARY KEY,
   phase_details INT FOREIGN KEY REFERENCES phase_details(id),
   part_mark VARCHAR(50),
   qty INT
)

4. fabrication (
   id INT PRIMARY KEY,
   part_mark INT FOREIGN KEY REFERENCES part_mark(id),
   comp_qty INT,
   completed_on DATE
)

=== QUERY RULES ===
1. Use explicit JOIN conditions
2. Always use COALESCE(f.comp_qty, 0)
3. Group by part_mark.id
4. Maintain 1:many relationships
5. Include WHERE clauses for filtering
"""

# Initialize agent
try:
    agent = Agent(
        model=Groq(
            id="qwen-2.5-32b",
            api_key=groq_api_key,
            temperature=0.3
        ),
        tools=[SQLTools(db_url=db_url)],
        system_message=system_message,
        tool_choice="none",  # Disable automatic tool calls
        markdown=True
    )
except Exception as e:
    st.error(f"Failed to initialize agent: {str(e)}")
    st.stop()

# Streamlit Interface
st.set_page_config(page_title="Intelligent DataMiner", page_icon="📊")
st.title("💡 Intelligent DataMiner")
st.write("Request data insights, and I'll provide the information you need.")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Enter your SQL query request (e.g. 'Show current balance for order 00001'):"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Display assistant response
    with st.chat_message("assistant"):
        with st.spinner("Thinking....."):
            try:
                response = agent.run(prompt)
                response_content = response.get_content_as_string()
                st.markdown(response_content)
                
                # Add assistant response to chat history
                st.session_state.messages.append({"role": "assistant", "content": response_content})
            except Exception as e:
                error_msg = f"Sorry, I encountered an error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

