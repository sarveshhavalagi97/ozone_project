import os
import streamlit as st
from agno.agent import Agent
from agno.tools.sql import SQLTools
from agno.models.groq import Groq
from dotenv import load_dotenv
from PIL import Image
import requests
from io import BytesIO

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

# MySQL config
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
        tool_choice="none",
        markdown=True
    )
except Exception as e:
    st.error(f"Failed to initialize agent: {str(e)}")
    st.stop()

# Streamlit Interface
st.set_page_config(
    page_title="Construction Data Analyst",
    page_icon="🏗️",
    layout="wide"
)

# Add custom CSS
st.markdown(f"""
    <style>
        [data-testid="stAppViewContainer"] {{
            background: #f5f5f5;
        }}
        
        .main .block-container {{
            max-width: 100%;
            padding: 2rem 1rem;
        }}
        
        .stChatInput {{
            background: white;
            border-radius: 8px;
            padding: 1rem;
        }}
        
        .stChatMessage {{
            background: white !important;
            border-radius: 8px;
            padding: 1rem;
            margin: 0.5rem 0;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        
        .image-container {{
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100%;
            padding: 1rem;
        }}
        
        .chat-container {{
            padding: 1rem;
            height: calc(100vh - 200px);
            overflow-y: auto;
        }}
    </style>
""", unsafe_allow_html=True)

# Main layout columns
col1, col2 = st.columns([1, 1], gap="medium")

# Left column - Image
with col1:
    st.markdown("""
    <div class="image-container">
        <img src="https://cdn.ca.emap.com/wp-content/uploads/sites/8/2023/02/Building-the-Construction-Workforce.jpg" 
             style="max-width:100%; border-radius:10px; box-shadow:0 4px 8px rgba(0,0,0,0.2);">
    </div>
    """, unsafe_allow_html=True)
    
    # st.markdown("""
    # <div style="margin-top:1rem; text-align:center;">
    #     <h3>Project Visualization</h3>
    #     <p>Real-time construction progress tracking</p>
    # </div>
    # """, unsafe_allow_html=True)

# Right column - Chatbot
with col2:
    st.title("🏗️ Construction Data Chatbot")
    st.markdown("""
        <div style='margin-bottom: 1rem; color: #2d3436;'>
            Ask questions about project status, materials, and timelines
        </div>
    """, unsafe_allow_html=True)
    
    # Chat container
    with st.container(height=500, border=False):
        # Display chat history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # User Input at bottom of right column
    if prompt := st.chat_input("Ask about project status (e.g. 'Current progress for order 00001'):"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Analyzing project data..."):
                try:
                    response = agent.run(prompt)
                    response_content = response.get_content_as_string()
                    st.markdown(response_content)
                    st.session_state.messages.append({"role": "assistant", "content": response_content})
                except Exception as e:
                    error_msg = f"⚠️ Error retrieving data: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})