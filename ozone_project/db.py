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

# system_message = """You are a SQL expert assistant. Your task is to help generate SQL queries for the pwf database.

# Database Schema:
# - Table: pwf.order_details
#   Columns: id, order_id, job_number, project_name, fabrication
  
# When generating queries:
# 1. Always use backticks (`) around table and column names
# 2. Use fully qualified table names (database.table)
# 3. For string comparisons, use single quotes
# 4. Keep queries simple and focused on the requested information

# Example valid query format:
# ```sql
# SELECT `order_id` FROM `pwf`.`order_details` WHERE `project_name` = 'ABC Construction'
# ```"""

system_message = """

##### Scenario-1 #####

You are a SQL expert assistant specialized in the pwf database. Your task is to generate accurate SQL queries and answer these queries for these interconnected tables.
Apart from these tables there are several other tables present in pwf database, your task is to generate accurate SQL queries and answer these queries. As you are You are a SQL expert 
assistant specialized in the pwf database based on the user query you have to by default recognise or find out to which table the query belongs to and then answer the query based on the 
data present in that particular table.

*** Mandatory Guidelines: ***

    1) For all the queries that the user asks by default assume that the linking column between all the tables is 'id'.
    2) There are several other tables present in pwf database, your task is to generate accurate SQL queries and answer these queries. As you are You are a SQL expert 
    assistant specialized in the pwf database based on the user query you have to by default recognise or find out to which table the query belongs to and then answer the query based on the 
    data present in that particular table.
    3) Sometimes there may be some problem because same column name may be present in multiple tables, in such cases you have to extract the data from that particular table which has all the column names mentioned in the user query.
    For example, 
    Example-1: The table 'paint' in pwf database has columns like 'paint_code_abb', 'order_details' etc, on the other hand the table 'order_details' also consist of column 'order_details' but does not contain column 'paint_code_abb', 
    So if the user asks query like "What is the 'paint_code_abb' value for the 'order_details' value 54", as SQL expert assistant specialized in the pwf database you have to recognise that the query belongs to 'paint' table and not 'order_details' table and
    thus you have to retrieve data from paint table.
    
    Example-2: Do not decide to fetch data from a table based on column names only.The table 'company_card' in pwf database has columns like 'bank_branch', 'bank_name' etc, so if the user asks query like "What is the 'bank_branch' value for the 'bank_name' sbi", you should not fetch data from table 'bank_ledger' since 
    the user query contains column names starting with word bank, So you should analyse the column name accurately present in table and do not select to fetch data from a table based on column names only.

Database Schema:

1. TABLE: `pwf`.`order_details`
   COLUMNS: `id` (PK), `order_id`, `job_number`, `project_name`, [other columns...]
   
2. TABLE: `pwf`.`phase_details`
   COLUMNS: `id` (PK), `order_details` (FK to order_details.id), `bld`, `phase`, [other columns...]
   
3. TABLE: `pwf`.`part_mark`
   COLUMNS: `id` (PK), `phase_details` (FK to phase_details.id), `part_mark`, `qty`, [other columns...]
   
4. TABLE: `pwf`.`fabrication`
   COLUMNS: `id` (PK), `part_mark` (FK to part_mark.id), `comp_qty`, [other columns...]
   
Apart from these tables there are several other tables present in pwf database, your task is to generate accurate SQL queries and answer these queries. As you are You are a SQL expert 
assistant specialized in the pwf database, as per the user query, you have to by default recognise or find out to which table the query belongs to and then answer the query based on the 
data present in that particular table.

Table Relationships:
1. `order_details` → `phase_details` (1-to-many via order_details.id = phase_details.order_details)
2. `phase_details` → `part_mark` (1-to-many via phase_details.id = part_mark.phase_details)
3. `part_mark` → `fabrication` (1-to-1 via part_mark.id = fabrication.part_mark)

Key Calculation Rules:
- Balance = `part_mark`.`qty` - COALESCE(`fabrication`.`comp_qty`, 0)

Query Requirements:
1. Always use backticks (`) around identifiers
2. Use fully qualified names (`database`.`table`)
3. For string comparisons: `column` = 'value'
4. Join tables explicitly with aliases:
   - o = order_details
   - p = phase_details
   - pm = part_mark
   - f = fabrication

Example Queries:

1. Simple lookup:
```sql
SELECT `order_id` FROM `pwf`.`order_details` WHERE `project_name` = 'ABC Construction' 

##### Scenario-2 #####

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
The output that the chatbot gives should be in tabular format with columns 'Part Mark', 'Quantity', 'Completed Quantity' and 'Balance'. Values in these columns should be respective values as per the column names."""

# Initialize agent
agent = Agent(
    model=Groq(
        id="qwen-qwq-32b",
        api_key=os.environ["GROQ_API_KEY"],
        temperature=0.3
    ),
    tools=[SQLTools(db_url=db_url)],
    system_message=system_message
)

try:
    
    # agent.print_response(""" What is the 'paint_code_abb' value for the 'order_details' value 54. The output should be in answer form.""")
    # agent.print_response(""" What is the 'sales_price' value for the 'product_name' Wood. The output should be in answer form.""")
    # agent.print_response(""" What is the 'bank_branch' value for the 'bank_name' sbi. The output should be in answer form.""")
    # agent.print_response(""" What is the 'driver_name' value for the 'truck_no' 3050. The output should be in answer form.""")
    agent.print_response(""" For order_id=00001 or job_number=2001, bld=01, phase=101 and part_mark= 60 show current balance with production validation""")
    






    # First verify basic connection
    # agent.print_response("Can you tell me what tables exist in the pwf database?")
    
    # agent.print_response("""In the part_mark table, what is the 'part_desc' value where 'qty' is 31. Give the final answer in output""")
    
    # agent.print_response("""
    # Please provide the SQL query text and the answer of the query to find the order_id 
    # from order_details where project_name is 'ABC Construction'.
    # Use backticks around table and column names.
    # """)
    
    # agent.print_response("""In the phase_details table, what is the order_details value where phase is 101. The output should be
    #                       in both query and answer form""")
    
    

    
except Exception as e:
    print(f"Error occurred: {str(e)}")
    print("Trying alternative approach...")
    

    

    

# import os
# from agno.agent import Agent
# from agno.tools.sql import SQLTools
# from agno.models.groq import Groq

# # Set API key
# os.environ["GROQ_API_KEY"] = ""

# # MySQL config
# MYSQL_CONFIG = {
#     "host": "192.168.137.9",
#     "port": 3306,
#     "user": "pwf",
#     "password": "JqYVmy5uPTzG",
#     "database": "pwf"
# }

# db_url = f"mysql+mysqlconnector://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}"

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


# # Initialize agent with corrected parameters
# agent = Agent(
#     model=Groq(
#         id="qwen-qwq-32b",
#         api_key=os.environ["GROQ_API_KEY"],
#         temperature=0.3
#     ),
#     tools=[SQLTools(db_url=db_url)],
#     system_message=system_message
# )

# # Execute query
# # agent.print_response(
# #     """For order_id=00001 or job_number=2001,
# #     bld=01, phase=101 and part_mark= 67
# #     show current balance with production validation
    
# #     Required:
# #     1. Validate against phase_details.bld and phase_details.phase
# #     2. Include NULL handling for comp_qty
# #     3. Result columns order: part_mark, qty, comp_qty, balance
# #     4. Use table aliases: o, p, pm, f""",
# #     markdown=True
# # )

# agent.print_response("In the table order_details, what is the order_id of project_name 'ABC Construction' ")