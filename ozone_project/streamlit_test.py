import os
import re
from datetime import datetime
import streamlit as st
from agno.agent import Agent
from agno.tools.sql import SQLTools
from agno.models.groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Set API key
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    st.error("GROQ_API_KEY not found in environment variables")
    st.stop()

# MySQL config - all from environment variables
mysql_config = {
    "host": os.getenv("MYSQL_HOST"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE")
} 

if not all(mysql_config.values()):
    st.error("Missing required MySQL configuration")
    st.stop()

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
1. Always use explicit JOIN conditions
2. Use proper WHERE clauses to filter results
3. Maintain table relationships (1:many, etc.)
4. For date fields, use proper date formatting
5. Always include relevant columns in SELECT
6. For aggregate queries, include proper GROUP BY

=== RESPONSE FORMATTING ===
- Always return results in clear markdown tables
- Include column headers
- Format dates properly
- For large results, suggest filters or LIMIT
"""

# Initialize agent
try:
    agent = Agent(
        model=Groq(
            id="qwen-qwq-32b",
            api_key=groq_api_key,
            temperature=0.3
        ),
        tools=[SQLTools(db_url=db_url)],
        system_message=system_message,
        tool_choice="none",
        markdown=True
    )
except Exception as e:
    st.error(f"Failed to initialize agent: {str(e)}")
    st.stop()

def extract_params(text):
    """Extract any potential parameters from user query"""
    params = {
        'order_id': None,
        'job_number': None,
        'bld': None,
        'phase': None,
        'part_mark': None,
        'date': None
    }
    
    # Simple pattern matching for common fields
    patterns = {
        'order_id': r'(?:order_id|order\s*id)[=:\s]+(\d{5})',
        'job_number': r'(?:job_number|job\s*number)[=:\s]+(\d{4})',
        'bld': r'(?:bld|building)[=:\s]+(\d{2})',
        'phase': r'phase[=:\s]+(\d{3})',
        'part_mark': r'(?:part_mark|part\s*mark)[=:\s]+(\d{1,2})',
        'date': r'date[=:\s]+(\d{4}-\d{2}-\d{2})'
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            params[key] = match.group(1)
    
    return params

def format_sql_result(result):
    """Format raw SQL results into markdown tables"""
    if isinstance(result, str):
        return result
    
    if not result or not isinstance(result, list):
        return "No results found"
    
    # Handle both dict rows and list rows
    if isinstance(result[0], dict):
        headers = list(result[0].keys())
        rows = [list(row.values()) for row in result]
    else:
        headers = ["Column " + str(i+1) for i in range(len(result[0]))]
        rows = result
    
    # Build markdown table
    markdown = "| " + " | ".join(headers) + " |\n"
    markdown += "| " + " | ".join(["---"] * len(headers)) + " |\n"
    
    for row in rows:
        formatted_row = []
        for item in row:
            if item is None:
                formatted_row.append("NULL")
            elif isinstance(item, datetime.date):
                formatted_row.append(item.strftime('%Y-%m-%d'))
            else:
                formatted_row.append(str(item))
        markdown += "| " + " | ".join(formatted_row) + " |\n"
    
    return markdown

# Streamlit Interface
st.set_page_config(page_title="Database Query Assistant", page_icon="📊")
st.title("📊 Database Query Assistant")
st.write("""
Ask natural language questions about:
- Orders and job numbers
- Buildings and phases
- Part marks and quantities
- Fabrication progress
""")

with st.expander("💡 Example Queries"):
    st.write("""
    - "Show all orders created last month"
    - "List part marks for job number 2001, building 05"
    - "What's the total quantity for phase 101?"
    - "Show fabrication progress for part mark 58"
    - "Count orders by site location"
    - "Which buildings have part marks with quantity > 100?"
    """)

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Ask any question about the data (e.g. 'Show orders created last month')"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    with st.chat_message("assistant"):
        with st.spinner("Analyzing your question..."):
            try:
                # Pass the full query to the agent
                response = agent.run(prompt)
                content = response.get_content_as_string()
                
                # Check if the response contains SQL results (this may need adjustment based on actual response format)
                if "SELECT" in content.upper() or "FROM" in content.upper():
                    # Try to get the actual results if available
                    try:
                        # This assumes the SQLTools stores results in some accessible way
                        # You may need to modify this based on how your SQLTools actually returns results
                        if hasattr(response, 'tool_output') and isinstance(response.tool_output, dict):
                            results = response.tool_output.get('results')
                            if results:
                                content = format_sql_result(results)
                    except Exception as e:
                        st.warning(f"Couldn't format results: {str(e)}")
                
                st.markdown(content)
                st.session_state.messages.append({"role": "assistant", "content": content})
                
            except Exception as e:
                error = f"Error processing request: {str(e)}"
                st.error(error)
                st.session_state.messages.append({"role": "assistant", "content": error})

# Add clear conversation button
if st.button("Clear Conversation"):
    st.session_state.messages = []
    st.experimental_rerun()