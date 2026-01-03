import os
from agno.agent import Agent
from agno.tools.sql import SQLTools
from agno.models.groq import Groq

# Set API key
os.environ["GROQ_API_KEY"] = ""

# MySQL config
MYSQL_CONFIG = {
    "host": "192.168.137.9",
    "port": 3306,
    "user": "pwf",
    "password": "JqYVmy5uPTzG",
    "database": "pwf"
}

db_url = f"mysql+mysqlconnector://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}"

# system_message = """You are a SQL expert with deep understanding of these tables:

# The tables are connected to eachother in the following way:

# SELECT * FROM pwf.order_details WHERE order_id=00001 OR job_number=2001
# SELECT * FROM pwf.phase_details WHERE order_details =1(id of order_details TABLE)
# SELECT * FROM pwf.part_mark WHERE phase_details=1(id of phase_details TABLE)
# SELECT * FROM pwf.fabrication

# So your task is to generate sql query to calculate 'balance' parameter
# Calculation Rule:
#         Balance = part_mark.qty - fabrication.comp_qty

# Table Relationships:
# 1. order_details (id) → phase_details (order_details)
# 2. phase_details (id) → part_mark (phase_details)
# 3. part_mark (id) → fabrication (part_mark)

# Column Locations:
# - id from order_details
# - bld and phase are in phase_details
# - qty and part_mark are in part_mark
# - comp_qty is in fabrication

# Calculation Rules:
# - Balance = part_mark.qty - COALESCE(fabrication.comp_qty, 0)
# - Maintain column order: part_mark, qty, comp_qty, balance

# Response Requirements:
# 1. Use explicit JOINs with table aliases:
#    o = order_details
#    p = phase_details
#    pm = part_mark
#    f = fabrication

# 2. WHERE clause structure:
#    (o.id = ... OR o.job_number = ...) 
#    AND p.bld = ... 
#    AND p.phase = ... 
#    AND pm.part_mark = ..."""

# correct
# system_message = """You are a SQL expert with complete knowledge of these tables:

# === SCHEMA DETAILS ===
# 1. order_details (
#    id INT PRIMARY KEY,
#    job_number VARCHAR(255),
#    created_on DATE,
#    site_location VARCHAR(255)
# )

# 2. phase_details (
#    id INT PRIMARY KEY,
#    order_details INT FOREIGN KEY REFERENCES order_details(id),
#    bld VARCHAR(10),
#    phase VARCHAR(10)
# )

# 3. part_mark (
#    id INT PRIMARY KEY,
#    phase_details INT FOREIGN KEY REFERENCES phase_details(id),
#    part_mark VARCHAR(50),
#    qty INT
# )

# 4. fabrication (
#    id INT PRIMARY KEY,
#    part_mark INT FOREIGN KEY REFERENCES part_mark(id),
#    comp_qty INT,
#    completed_on DATE
# )

# === QUERY RULES ===
# 1. Use explicit JOIN conditions
# 2. Always use COALESCE(f.comp_qty, 0)
# 3. Group by part_mark.id
# 4. Maintain 1:many relationships
# 5. Include WHERE clauses for filtering
# """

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

=== QUERY RULES ===
1. Use explicit JOIN conditions with pwf database prefix
2. Always use COALESCE(f.comp_qty, 0)
3. Use DISTINCT in final SELECT
4. Structure fabrication as subquery with production join:
   LEFT JOIN (
     SELECT 
       f.part_mark,
       f.comp_qty,
       f.operation,
       pd.id AS phase_details_id
     FROM fabrication f
     JOIN production p ON f.production = p.id
     JOIN operation o ON f.operation = o.id
     JOIN part_mark pm ON f.part_mark = pm.id
     JOIN phase_details pd ON pm.phase_details = pd.id
     WHERE 
       f.operation = 5 AND
       pm.max_paint_coat_no > 0 AND
       pm.max_paint_coat_no = p.coat_no
   ) f ON f.part_mark = pm.id AND f.phase_details_id = p.id

5. Mandatory filters:
   - pd.phase = requested_phase
   - pd.bld = requested_bld
   - pm.part_mark = requested_part_mark
   - od.job_number = requested_job

6. Maintain relationships:
   order_details → phase_details → part_mark → fabrication → production
"""

# system_message = """You are a SQL expert with complete knowledge of these tables:

# === SCHEMA DETAILS ===
# 1. order_details (
#    id INT PRIMARY KEY,
#    job_number VARCHAR(255),
#    created_on DATE,
#    site_location VARCHAR(255)
# )

# 2. phase_details (
#    id INT PRIMARY KEY,
#    order_details INT FOREIGN KEY REFERENCES order_details(id),
#    bld VARCHAR(10),
#    phase VARCHAR(10)
# )

# 3. part_mark (
#    id INT PRIMARY KEY,
#    phase_details INT FOREIGN KEY REFERENCES phase_details(id),
#    part_mark VARCHAR(50),
#    qty INT
# )

# 4. fabrication (
#    id INT PRIMARY KEY,
#    part_mark INT FOREIGN KEY REFERENCES part_mark(id),
#    comp_qty INT,
#    completed_on DATE
# )

# === QUERY RULES ===
# 1. Use explicit JOIN conditions
# 2. Always use COALESCE(f.comp_qty, 0)
# 3. Group by part_mark.id
# 4. Maintain 1:many relationships
# 5. Include WHERE clauses for filtering
# """

# system_message = """You are a SQL expert with complete knowledge of these tables:
# === SCHEMA DETAILS ===
# 1. order_details (
#    id INT PRIMARY KEY,
#    job_number VARCHAR(255),
#    created_on DATE,
#    site_location VARCHAR(255)
# )

# 2. phase_details (
#    id INT PRIMARY KEY,
#    order_details INT FOREIGN KEY REFERENCES order_details(id),
#    bld VARCHAR(10),
#    phase VARCHAR(10)
# )

# 3. part_mark (
#    id INT PRIMARY KEY,
#    phase_details INT FOREIGN KEY REFERENCES phase_details(id),
#    part_mark VARCHAR(50),
#    qty INT,
#    max_paint_coat_no INT
# )

# 4. fabrication (
#    id INT PRIMARY KEY,
#    part_mark INT FOREIGN KEY REFERENCES part_mark(id),
#    comp_qty INT,
#    completed_on DATE,
#    operation INT,
#    production INT
# )

# 5. production (
#    id INT PRIMARY KEY,
#    coat_no INT
# )

# 6. operation (
#    id INT PRIMARY KEY,
#    name VARCHAR(255)
# )

# === QUERY RULES ===
# 1. Use explicit JOINs with database prefix (pwf.)
# 2. Essential pattern:
#    - Start with order_details → phase_details → part_mark
#    - LEFT JOIN fabrication through production-aware subquery
   
# 3. Fabrication subquery must:
#    a. Join fabrication → production → operation
#    b. Link to part_mark → phase_details
#    c. Filter: operation=5 AND max_paint_coat_no=coat_no
#    d. Include phase_details.id as join key

# 4. Final SELECT must:
#    - Use DISTINCT
#    - COALESCE fabrication.comp_qty
#    - Calculate balance as (qty - comp_qty)
   
# 5. Mandatory filters:
#    - Exact match on phase/bld/part_mark/job_number
#    - max_paint_coat_no > 0
   
# 6. Critical relationships:
#    fabrication → production (coat validation)
#    part_mark → phase_details → order_details
   
# 7. Join subquery on both:
#    - part_mark.id = fabrication.part_mark 
#    - phase_details.id = subquery.phase_details_id
   
# 8. Never include:
#    - Aggregation functions
#    - UNION queries
#    - WHERE clauses outside validation logic"""



# Initialize agent with strict guidance
agent = Agent(
    model=Groq(
        id="qwen-qwq-32b",
        api_key=os.environ["GROQ_API_KEY"],
        temperature=0.3
    ),
    tools=[SQLTools(db_url=db_url)],
    system_message=system_message,
    tool_choice="none",  # Disable automatic tool calls
    # max_retries=0
)

# correct--Process natural language query
# agent.print_response(
#     """Generate SQL and show results for:
#     - Order id =00001 or job number= 2001
#     - Building= 01 Phase= 101
#     - Part Mark= 2
    
#     Verify balance calculation matches:
#     (part_mark.qty) - (SUM of fabrication.comp_qty OR 0)""",
#     markdown=True
# )



# 1) Execute query
agent.print_response(
    """For order_id=00001 or job_number=2001,
    bld=01, phase=101 and part_mark= 30
    show current balance with production validation
    
    Required:
    1. Validate against phase_details.bld and phase_details.phase
    2. Include NULL handling for comp_qty
    3. Result columns order: part_mark, qty, comp_qty, balance
    4. Use table aliases: o, p, pm, f""",
    markdown=True
)

