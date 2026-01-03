import os
import re
import streamlit as st
from agno.agent import Agent
from agno.tools.sql import SQLTools
from agno.models.groq import Groq

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Set API key
os.environ["GROQ_API_KEY"] = ""

# MySQL config (retained but not used in execution)
MYSQL_CONFIG = {
    "host": "192.168.137.9",
    "port": 3306,
    "user": "pwf",
    "password": "JqYVmy5uPTzG",
    "database": "pwf"
}

db_url = f"mysql+mysqlconnector://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}"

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
   qty INT,
   max_paint_coat_no INT
)

4. fabrication (
   id INT PRIMARY KEY,
   part_mark INT FOREIGN KEY REFERENCES part_mark(id),
   comp_qty INT,
   completed_on DATE,
   operation INT,
   production INT
)

5. production (
   id INT PRIMARY KEY,
   coat_no INT
)

6. operation (
   id INT PRIMARY KEY,
   name VARCHAR(255)
)

=== CRITICAL FIXES REQUIRED ===
1. In fabrication subquery:
   - Filter using operation.id = 5 (NOT name)
   - Use table alias 'op' for operation
   - Reference production.coat_no directly

=== QUERY RULES ===
1. Essential pattern:
   - Start with order_details → phase_details → part_mark
   - LEFT JOIN fabrication through production-aware subquery
   
2. Fabrication subquery must:
   a. Join fabrication → production ON f.production = p.id
   b. Join operation ON f.operation = op.id
   c. Filter: op.id = 5 AND pm.max_paint_coat_no = p.coat_no
   d. Select phase_details.id through joined tables

3. Final SELECT must:
   - Use COALESCE(f.comp_qty, 0)
   - Calculate balance as (pm.qty - COALESCE(f.comp_qty, 0))

4. Strict prohibitions:
   - Never use operation.name in filters
   - Never include unused columns in subqueries
   - No database prefix (remove pwf.)

=== RESPONSE FORMAT ===
Return ONLY the SQL query wrapped in ```sql code blocks and final output from this sql query"""

# Initialize agent
try:
    agent = Agent(
        model=Groq(
            id="gemma2-9b-it",
            api_key=os.environ["GROQ_API_KEY"],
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

# Streamlit Interface
st.set_page_config(page_title="Production Validator", page_icon="⚙️")
st.title("🔍 Production Validation Analyst")
st.write("Generate production SQL queries with validation rules")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Enter production query request (e.g. 'Show balance for job 2001'):"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Display assistant response
    with st.chat_message("assistant"):
        with st.spinner("Generating SQL query..."):
            full_response = ""
            try:
                response = agent.run(prompt)
                response_content = response.get_content_as_string()
                
                # Extract SQL from either code block or raw response
                sql_match = re.search(r'```sql\n(.*?)\n```', response_content, re.DOTALL)
                if sql_match:
                    formatted_sql = sql_match.group(1).strip()
                    full_response = f"```sql\n{formatted_sql}\n```"
                else:
                    full_response = f"```sql\n{response_content}\n```"
                
                st.markdown(full_response)

            except Exception as e:
                error_msg = f"⚠️ Generation Error: {str(e)}"
                st.error(error_msg)
                full_response = error_msg
            
            # Add assistant response to chat history
            st.session_state.messages.append({"role": "assistant", "content": full_response})