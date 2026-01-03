from sqlalchemy import create_engine
import requests
import json

# Configuration - Update with your MySQL credentials
MYSQL_CONFIG = {
    "host": "192.168.137.9",
    "port": "3306",
    "username": "pwf",
    "password": "JqYVmy5uPTzG",
    "database": "pwf"
}

# Groq API configuration
GROQ_API_KEY = ""  # Replace with your Groq API key
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

class DatabaseManager:
    def __init__(self):
        self.engine = None
        
    def connect(self):
        try:
            connection_uri = (
                f"mysql+mysqlconnector://{MYSQL_CONFIG['username']}:"
                f"{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:"
                f"{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}"
            )
            self.engine = create_engine(connection_uri)
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    def execute_query(self, query):
        try:
            with self.engine.connect() as conn:
                result = conn.execute(query)
                return result.fetchall()
        except Exception as e:
            print(f"Query execution error: {e}")
            return None

class QueryProcessor:
    def __init__(self):
        self.db = DatabaseManager()
        
    def get_groq_response(self, prompt):
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "qwen-2.5-32b",  # Groq model name
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        try:
            response = requests.post(GROQ_API_URL, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Groq API error: {e}")
            return None
        
    def generate_sql(self, question):
        prompt = f"""Generate SQL query for the question based on these relationships:
        - order_details.id = phase_details.order_details
        - phase_details.id = part_mark.phase_details
        - part_mark.id = fabrication.part_mark
        - Balance = part_mark.qty - fabrication.comp_qty (direct 1:1 subtraction)
        
        Required columns:
        - order_details: id (as order_id), job_number
        - phase_details: bld, phase
        - part_mark: part_mark, qty
        - fabrication: comp_qty

        Example SQL for "Balance for order 00001, bld 01 phase 101, part_mark '1A'":
        SELECT 
            pm.part_mark,
            pm.qty,
            f.comp_qty,
            pm.qty - f.comp_qty AS balance
        FROM order_details o
        JOIN phase_details p ON o.id = p.order_details
        JOIN part_mark pm ON p.id = pm.phase_details
        JOIN fabrication f ON pm.id = f.part_mark
        WHERE (o.id = '00001' OR o.job_number = '2001')
          AND p.bld = '01'
          AND p.phase = '101'
          AND pm.part_mark = '1A'

        Current Question: {question}
        SQL Query:"""
        
        return self.get_groq_response(prompt)
        
    def generate_response(self, question, result):
        prompt = f"""Convert SQL result to natural language response:
        Question: {question}
        Result: {result}
        
        Response Template:
        For order [order_id/job_number], building [bld] phase [phase]:
        - Part Mark: [part_mark]
        - Total Quantity: [qty]
        - Completed Quantity: [comp_qty]
        - Balance Calculation: [qty] - [comp_qty] = [balance]
        Final Balance: **[balance]**
        """
        
        return self.get_groq_response(prompt)

    def process_question(self, question):
        if not self.db.connect():
            return "Database connection failed"
            
        sql_query = self.generate_sql(question)
        print("Generated SQL:", sql_query)
        
        result = self.db.execute_query(sql_query)
        print("Query Result:", result)
        
        if not result:
            return "Error executing query"
            
        return self.generate_response(question, result)

if __name__ == "__main__":
    processor = QueryProcessor()
    question = (
        "For order_id 00001 or job_number 2001, "
        "bld 01, phase 101 and part_mark '1' "
        "what is the Balance value?"
    )
    response = processor.process_question(question)
    print("\nFinal Answer:")
    print(response)