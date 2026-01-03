import os
import re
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
if "params" not in st.session_state:
    st.session_state.params = {
        'order_id': None,
        'job_number': None,
        'bld': None,
        'phase': None,
        'part_mark': None
    }
if "original_query" not in st.session_state:
    st.session_state.original_query = None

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
5. Include WHERE clauses using parameters from the query context
6. Use these parameters when available:
   - order_id or job_number
   - bld (2 digits)
   - phase (3 digits)
   - part_mark (1-80)
   
Sometimes the user can provide just the values of these fields without mentioning the field's name in such cases the
model has to bydefault understand to which particular field it belongs to. 
1) The 'order_id' will be usually of 5 digit number and usually the starting 3-4 digits will be 0's. 
Example- 00001, 00009, 00012, 00055, 00023 etc

2) The 'job_number' will be usually of 4 digit number. Example- 2001, 2002, 8003, 6767 etc.

3) The 'bld' or 'building' will be usually of 2 digit number. Example- 01,02,10,55,33,20,26,19 etc.

4) The 'phase' will be usually of 3 digit number. Example- 101,102,100,201,222 etc.

5) The 'part_mark' will be usually of 2 digit number ranging from 1 to 80. Example- 55,1,80,50 etc.

6) If user provides only 3 fields
    1) order_id or job_number,
    2) bld, 
    3) phase value 
then chatbot has to provide 'balance' values of all the 80 part_mark values so it should not ask for part_mark value separately in reply.

As I mentioned earlier sometimes the user can provide just the values of these fields without mentioning the field's name in such cases the model has to bydefault understand to which particular field it belongs to.

Example 1-
For 00001-01-101-58, give the balance value. Here the model has to understand that 00001 is 'order id',
01 is 'bld' or 'building', 101 is 'phase' and 58 is 'part_mark'.
The values in '00001-01-101-58' can be in jumbled order for example it can be '01-00001-58-101' in such cases also the model has to identify to which value belongs to which field.

Example 2-
User: For 2001-222-12, give the balance value.
Chatbot reply: Please provide 'bld' or 'building' value.
User: bld is 10
Now the chatbot has to provide the balance value based on job_number= 2001, phase= 222, part_mark=12, bld= 10.
Here also, the values in '2001-10-222-12' can be in jumbled order for example it can be '10-12-2001-222' in such cases also the model has to identify to which value belongs to which field.

Example 3-
User: For 00001-222-12, give the balance value.
Chatbot reply: Please provide 'bld' or 'building' value.
User: bld is 10
Now the chatbot has to provide the balance value based on order_id= 00001, phase= 222, part_mark=12, bld= 10.
Here also, the values in '2001-10-222-12' can be in jumbled order for example it can be '10-12-2001-222' in such cases also the model has to identify to which value belongs to which field.

=== IMPORTANT QUERY CASES ===
1. When user provides order_id or job_number, bld, phase AND part_mark:
   - Return balance for that specific part_mark

2. When user provides ONLY order_id or job_number, bld, phase (no part_mark):
   - Return balances for ALL part_marks (1-80)
   - DO NOT ask for part_mark in this case
   - Format as a table showing part_mark and balance values

3. When missing any of order_id or job_number, bld, or phase:
   - Prompt for the missing fields
   
=== CHATBOT OUTPUT ===
The output that the chatbot gives should be in tabular format with columns 'Part Mark', 'Quantity', 'Completed Quantity' and 'Balance'. Values in these columns should be respective values as per the column names.
"""



# Initialize agent
try:
    agent = Agent(
        model=Groq(
            id="deepseek-r1-distill-llama-70b",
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
    params = {
        'order_id': None,
        'job_number': None,
        'bld': None,
        'phase': None,
        'part_mark': None
    }
    
    # Split hyphen/separator format
    parts = re.split(r'[-,\s]+', text)
    parts = [p.strip() for p in parts if p.strip()]
    
    # First pass: Identify unambiguous fields
    remaining_parts = []
    for part in parts:
        # Order ID (5 digits with leading zeros)
        if re.fullmatch(r'^0{3,4}\d{1,2}$', part):
            params['order_id'] = part
        # Job number (4 digits)
        elif re.fullmatch(r'^\d{4}$', part):
            params['job_number'] = part
        # Phase (3 digits)
        elif re.fullmatch(r'^\d{3}$', part):
            params['phase'] = part
        else:
            remaining_parts.append(part)
    
    # Second pass: Handle 2-digit values (prioritize part_mark)
    for part in remaining_parts:
        # Part mark (1-80)
        if re.fullmatch(r'^([1-9]|[1-7][0-9]|80)$', part) and params['part_mark'] is None:
            params['part_mark'] = part
        # Bld (2 digits)
        elif re.fullmatch(r'^\d{2}$', part) and params['bld'] is None:
            params['bld'] = part
    
    # Key-value pairs (existing logic)
    patterns = {
        'order_id': r'(?:order_id|order\s*id)[=:\s]+(\d{5})',
        'job_number': r'(?:job_number|job\s*number)[=:\s]+(\d{4})',
        'bld': r'(?:bld|building)[=:\s]+(\d{2})',
        'phase': r'phase[=:\s]+(\d{3})',
        'part_mark': r'(?:part_mark|part\s*mark)[=:\s]+(\d{1,2})'
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            params[key] = match.group(1)
    
    return params

# def get_missing_params():
#     missing = []
#     # Only require either order_id or job_number
#     if not st.session_state.params['order_id'] and not st.session_state.params['job_number']:
#         missing.append('order_id or job_number')
#     if not st.session_state.params['bld']:
#         missing.append('bld')
#     if not st.session_state.params['phase']:
#         missing.append('phase')
#     if not st.session_state.params['part_mark']:
#         missing.append('part_mark')
#     return missing

def get_missing_params():
    missing = []
    # Check if we have either order_id or job_number
    if not st.session_state.params['order_id'] and not st.session_state.params['job_number']:
        missing.append('order_id or job_number')
    if not st.session_state.params['bld']:
        missing.append('bld')
    if not st.session_state.params['phase']:
        missing.append('phase')
    
    # Only require part_mark if we don't have all three other fields
    has_three_main_fields = (
        (st.session_state.params['order_id'] or st.session_state.params['job_number'])
        and st.session_state.params['bld']
        and st.session_state.params['phase']
    )
    
    if not st.session_state.params['part_mark'] and not has_three_main_fields:
        missing.append('part_mark')
    
    return missing

# Streamlit Interface
st.set_page_config(page_title="Intelligent DataMiner", page_icon="📊")
st.title("💡 Intelligent DataMiner")
st.write("Request data insights, and I'll provide the information you need.")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Enter your request (e.g. 'Show balance for 00001-01-101-58'):"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Check continuation context
    continuation = False
    if len(st.session_state.messages) >= 2:
        last_msg = st.session_state.messages[-2]
        if last_msg["role"] == "assistant" and "Please provide" in last_msg["content"]:
            continuation = True
    
    # Process input
    if continuation:
        new_params = extract_params(prompt)
        for k, v in new_params.items():
            if v: 
                st.session_state.params[k] = v
    else:
        st.session_state.params = {k: None for k in st.session_state.params}
        st.session_state.original_query = prompt
        new_params = extract_params(prompt)
        for k, v in new_params.items():
            if v: 
                st.session_state.params[k] = v
    
    # Check missing parameters with improved logic
    missing = get_missing_params()
    
    # Check if we have the three main fields (order_id/job_number, bld, phase)
    has_three_main_fields = (
        (st.session_state.params['order_id'] or st.session_state.params['job_number'])
        and st.session_state.params['bld']
        and st.session_state.params['phase']
    )
    
    # Only show missing prompt if we're actually missing required fields
    if missing and not has_three_main_fields:
        response = f"Please provide: {', '.join(missing)}"
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)
    else:
        # Build parameter context with all_part_marks flag
        params = st.session_state.params
        param_context = {
            'order_id': params['order_id'],
            'job_number': params['job_number'],
            'bld': params['bld'],
            'phase': params['phase'],
            'part_mark': params['part_mark'],
            'all_part_marks': not params['part_mark'] and has_three_main_fields
        }
        
        # Maintain original query structure
        final_query = f"{st.session_state.original_query}\n\nParameters: {param_context}"
        
        with st.chat_message("assistant"):
            with st.spinner("Analyzing..."):
                try:
                    # Pass both query and parameters to agent
                    response = agent.run(final_query)
                    content = response.get_content_as_string()
                    st.markdown(content)
                    st.session_state.messages.append({"role": "assistant", "content": content})
                    # Reset parameters for new queries
                    st.session_state.params = {k: None for k in st.session_state.params}
                    st.session_state.original_query = None
                except Exception as e:
                    error = f"Error processing request: {str(e)}"
                    st.error(error)
                    st.session_state.messages.append({"role": "assistant", "content": error})
                    st.session_state.params = {k: None for k in st.session_state.params}
                    st.session_state.original_query = None