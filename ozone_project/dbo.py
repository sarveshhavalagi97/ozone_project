import mysql.connector
import requests
import json
import pandas as pd
import re

# MySQL database configuration
MYSQL_HOST = "192.168.137.9"  # Use only the hostname or IP address
MYSQL_PORT = 3306  # Specify the port separately
MYSQL_USER = "pwf"
MYSQL_PASSWORD = "JqYVmy5uPTzG"
MYSQL_DATABASE = "pwf"

# Groq API configuration
GROQ_API_KEY = ""
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

class DatabaseManager:
    def __init__(self):
        self.connection = None
        self.table_dfs = {}  # Initialize table_dfs dictionary
        
    def connect(self):
        try:
            self.connection = mysql.connector.connect(
                host=MYSQL_HOST,
                port=MYSQL_PORT,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE
            )
            print("MySQL connection successful!")
            self._fetch_table_data()  # This should populate table_dfs
            return True
        except Exception as e:
            print(f"MySQL connection error: {e}")
            return False

    def _fetch_table_data(self):
        """Fetch sample data from all tables into DataFrames"""
        tables = ['order_details', 'phase_details', 'part_mark', 'fabrication']
        try:
            for table in tables:
                # Get column names
                # cursor in SQL is a database object used to retrieve and manipulate data row by row, rather than fetching an entire result set at once
                cursor = self.connection.cursor()
                cursor.execute(f"SELECT * FROM {table} LIMIT 5")
                columns = [col[0] for col in cursor.description]
                
                # Create DataFrame
                data = cursor.fetchall()
                self.table_dfs[table] = pd.DataFrame(data, columns=columns)
                cursor.close()
            print("Fetched table data into DataFrames successfully!")
        except Exception as e:
            print(f"Error fetching table data: {e}")

    def print_table_samples(self):
        """Print all tables as formatted DataFrames"""
        print("\nTable Samples:")
        for table_name, df in self.table_dfs.items():
            print(f"\n{table_name} (first 5 rows):")
            print(df.to_string(index=False))
            
    def execute_query(self, query):
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            result = cursor.fetchall()
            
            # Convert to DataFrame if results exist
            import pandas as pd  
            if result:
                columns = [col[0] for col in cursor.description]
                return pd.DataFrame(result, columns=columns)
            return None
        except Exception as e:
            print(f"Query execution error: {e}")
            return None
        finally:
            cursor.close()

class QueryProcessor:
    def __init__(self):
        self.db = DatabaseManager()

    # Add this missing method
    def get_groq_response(self, prompt):
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "qwen-2.5-32b",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 700,
            "stop": [";"]  # Ensure complete queries
        }
        
        try:
            response = requests.post(GROQ_API_URL, headers=headers, json=payload)
            response.raise_for_status()   # checks if the request was successful
            return response.json()["choices"][0]["message"]["content"]  # If the API request was successful, the code processes the response
        except Exception as e:
            print(f"Groq API error: {e}")
            return None
        
    '''
    The primary purpose of the _format_table_data function is to convert the raw table data (which is fetched 
    and stored as DataFrames) into a structured text format that can be used as input for generating SQL 
    queries via the Groq API. The Groq API works by receiving data in a textual format (e.g., a description 
    of the tables and their structure) to help it understand the relationships between the tables. This 
    allows the API to generate an accurate SQL query.
    '''

    def _format_table_data(self, table_name):
        """Format table DataFrame for prompt"""
        if table_name not in self.db.table_dfs:
            return f"{table_name}: No data available"
            
        df = self.db.table_dfs[table_name]  # it retrieves the associated DataFrame
        return f"""\n\n{table_name} structure (first 5 rows):
        Columns: {', '.join(df.columns)}
        Sample Data:
        {df.head().to_string(index=False)}"""
        
    
    # def generate_sql(self, question):
    #     # Get formatted table data using DataFrames
    #     order_details = self._format_table_data('order_details')
    #     phase_details = self._format_table_data('phase_details') 
    #     part_mark = self._format_table_data('part_mark')
    #     fabrication = self._format_table_data('fabrication')

    #     prompt = f"""DATABASE TABLE RELATIONSHIP ANALYSIS:

    #     TABLE RELATIONSHIP MAPPING:
    #     1. order_details → phase_details:
    #     - Relationship Type: One-to-Many
    #     - Joining Condition: order_details.id = phase_details.order_details
    #     - Meaning: One order can have multiple phase details
        
    #     2. phase_details → part_mark:
    #     - Relationship Type: One-to-Many
    #     - Joining Condition: phase_details.id = part_mark.phase_details
    #     - Meaning: One phase can have multiple part marks
        
    #     3. part_mark → fabrication:
    #     - Relationship Type: One-to-Many
    #     - Joining Condition: part_mark.id = fabrication.part_mark
    #     - Meaning: One part mark can have multiple fabrication entries

    #     TABLE STRUCTURE OVERVIEW:
    #     {order_details}
    #     {phase_details}
    #     {part_mark}
    #     {fabrication}

    #     QUERY GENERATION GUIDELINES:
    #     - Use fully qualified table names (pwf.tablename)
    #     - Implement joins based on established relationships
    #     - Ensure referential integrity
    #     - Use LEFT JOIN for potential partial data
    #     - Select distinct records
    #     - Include balance calculation
    #     - Verify specific conditions from user's question

    #     SPECIFIC REQUIREMENTS:
    #     - Select columns: part_mark, qty, COALESCE(comp_qty, 0) as Balance
    #     - Maintain 1:1 relationship logic
    #     - Apply precise filtering conditions
    #     - Include subquery for additional validation if needed

    #     Current Question: {question}
    #     Generate the SQL query that precisely answers the question:"""
        
    #     raw_sql = self.get_groq_response(prompt)
        
    #     # Clean up any potential formatting issues
    #     if raw_sql:
    #         return raw_sql.replace('```sql', '').replace('```', '').strip()
    #     return None
    # # # The purpose of this method is to generate an SQL query based on the provided question

    # def generate_sql(self, question):
    #     order_details = self._format_table_data('order_details')
    #     phase_details = self._format_table_data('phase_details') 
    #     part_mark = self._format_table_data('part_mark')
    #     fabrication = self._format_table_data('fabrication')

    #     prompt = f"""DATABASE QUERY CONSTRUCTION FRAMEWORK:

    #     SCHEMA RELATIONSHIP MAP:
    #     1. CORE JOIN PATH:
    #     order_details → phase_details → part_mark → fabrication
        
    #     2. RELATIONSHIP DETAILS:
    #     - order_details.id → phase_details.order_details (1:N)
    #     - phase_details.id → part_mark.phase_details (1:N) 
    #     - part_mark.id → fabrication.part_mark (1:N)
        
    #     3. REQUIRED JOINS:
    #     - INNER JOIN order_details → phase_details
    #     - INNER JOIN phase_details → part_mark
    #     - LEFT JOIN part_mark → fabrication
        
    #     4. BUSINESS RULES:
    #     - Balance = part_mark.qty - COALESCE(fabrication.comp_qty, 0)
    #     - Filter by phase/bld/job_number/part_mark combination
    #     - Maintain production coat number validation

    #     TABLE SCHEMAS:
    #     {order_details}
    #     {phase_details}
    #     {part_mark}
    #     {fabrication}

    #     QUERY CONSTRUCTION RULES:
    #     1. STRUCTURAL REQUIREMENTS:
    #     - Use explicit INNER JOIN for primary relationships
    #     - Implement LEFT JOIN for fabrication data
    #     - Include COALESCE for null compensation
    #     - Add production coat number validation
        
    #     2. COLUMN REQUIREMENTS:
    #     - Select part_mark first
    #     - Follow with qty from part_mark
    #     - Show calculated balance last
        
    #     3. FILTER MAPPING:
    #     - Map 'order_id' → order_details.id
    #     - Map 'job_number' → order_details.job_number
    #     - Map 'bld' → phase_details.bld
    #     - Map 'phase' → phase_details.phase
    #     - Map 'part_mark' → part_mark.part_mark
        
    #     4. VALIDATION CLAUSES:
    #     - fabrication.operation = 5
    #     - part_mark.max_paint_coat_no > 0
    #     - part_mark.phase_details = phase_details.id

    #     USER QUESTION: {question}

    #     GENERATE PURE SQL:
    #     - Use fully qualified table names
    #     - Maintain exact join order
    #     - Preserve all validation rules
    #     - Output only SQL code"""

    #     raw_sql = self.get_groq_response(prompt)
    #     return self._clean_sql(raw_sql)

    # def _clean_sql(self, sql):
    #     """Normalize SQL output"""
    #     if not sql:
    #         return None
            
    #     # Remove markdown formatting
    #     clean_sql = re.sub(r'```sql|```', '', sql).strip()
        
    #     # Standardize whitespace
    #     clean_sql = ' '.join(clean_sql.split())
        
    #     # Enforce case sensitivity
    #     replacements = {
    #         'pwf.': 'pwf.',
    #         'order_details': 'order_details',
    #         'phase_details': 'phase_details',
    #         'part_mark': 'part_mark',
    #         'fabrication': 'fabrication'
    #     }
        
    #     for pattern, replacement in replacements.items():
    #         clean_sql = re.sub(pattern, replacement, clean_sql, flags=re.IGNORECASE)
        
    #     return clean_sql

    def generate_sql(self, question):
    # Get formatted table data using DataFrames
        order_details = self._format_table_data('order_details')
        phase_details = self._format_table_data('phase_details') 
        part_mark = self._format_table_data('part_mark')
        fabrication = self._format_table_data('fabrication')

        prompt = f"""You are an expert SQL query generator. Your task is to generate an EXACT REPLICA of the Example SQL query structure, 
        with only the specific filter values changed based on the user's question.

        CRITICAL INSTRUCTIONS:
        1. DO NOT modify the SQL query structure AT ALL
        2. ONLY replace the specific filter values in the WHERE clauses
        3. Maintain EXACTLY the same JOIN structure, subquery structure, and conditions
        4. Replace only the literal values for:
        - pd.phase
        - pd.bld
        - od.job_number
        - pm.part_mark

        Table Structures:
        {order_details}
        {phase_details}
        {part_mark}
        {fabrication}

        Example SQL Query (DO NOT MODIFY THIS STRUCTURE):
        SELECT DISTINCT
        pm.part_mark,
        pm.qty,
        COALESCE(f.comp_qty, 0) AS comp_qty
        FROM
        pwf.order_details o
        JOIN
        pwf.phase_details p ON o.id = p.order_details
        JOIN
        pwf.part_mark pm ON pm.phase_details = p.id
        LEFT JOIN (
        SELECT
        f.part_mark,
        f.comp_qty,
        f.operation,
        f.production,
        pd.id AS phase_details_id
        FROM
        pwf.order_details od
        JOIN
        pwf.phase_details pd ON od.id = pd.order_details
        JOIN
        pwf.part_mark pm ON pm.phase_details = pd.id
        JOIN
        pwf.fabrication f ON f.part_mark = pm.id
        JOIN
        pwf.production p ON f.production = p.id
        JOIN
        pwf.operation o ON o.id = f.operation
        WHERE
        f.operation = 5
        AND pm.max_paint_coat_no > 0
        AND pm.max_paint_coat_no = p.coat_no
        AND pm.phase_details = p.phase_details
        AND pd.phase = 101
        AND pd.bld = 01
        AND od.job_number = 2001
        AND pm.part_mark = 7
        ) f ON f.part_mark = pm.id AND f.phase_details_id = p.id
        WHERE
        p.phase = 101
        AND p.bld = 01
        AND o.job_number = 2001
        AND pm.part_mark = 7;

        User's Question: {question}

        GENERATE THE SQL QUERY:
        1. Use the EXACT same query structure as the Example SQL
        2. ONLY replace the hardcoded values with values from the user's question
        3. Ensure ALL conditions remain the same
        4. ONLY modify the specific literal filter values
        
        Provide ONLY the SQL query. NO explanations, NO code blocks, NO markdown. Pure SQL query text."""
        
        raw_sql = self.get_groq_response(prompt)
        
        # Clean up any potential formatting issues
        if raw_sql:
            return raw_sql.replace('```sql', '').replace('```', '').strip()
        return None

    # responsible for converting the SQL query result into a human-readable balance report.  
    def generate_response(self, question, result):
        prompt = f"""Convert SQL results to multiple balance reports:
        Question: {question}
        Data: {result}
        
        Template:
        For Order [order_id/job_number] | Building [bld] Phase [phase]:
        - Part Mark: [part_mark]
        - Planned Qty: [qty]
        - Completed Qty: [comp_qty]
        - Individual Balance: [balance]
        """
        
        return self.get_groq_response(prompt)
     
    
    def process_question(self, question):
        if not self.db.connect():
            return "Database connection failed"
        
        # Print all tables as DataFrames
        self.db.print_table_samples()
            
        sql_query = self.generate_sql(question)
        print("\nGenerated SQL:", sql_query)
        
        if not sql_query:
            return "Error generating SQL query"
            
        result_df = self.db.execute_query(sql_query)
        print("\nQuery Result:")
        print(result_df.to_string(index=False) if result_df is not None else "No results")
        
        if result_df is None or result_df.empty:
            return "Error executing query"
            
        return self.generate_response(question, result_df)

if __name__ == "__main__":
    processor = QueryProcessor()
    question = (
        "For order_id= 00001 or job_number= 2001, "
        "bld= 01, phase= 101 and part_mark= 50"
        "what is the Balance value?"
    )
    response = processor.process_question(question)
    print("\nFinal Answer:")
    print(response)