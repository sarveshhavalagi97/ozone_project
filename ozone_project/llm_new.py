from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from sqlalchemy import create_engine
import pandas as pd
from langchain_ollama import ChatOllama


MYSQL_CONFIG = {
    "host": "192.168.137.9",
    "port": "3306",
    "username": "pwf",
    "password": "JqYVmy5uPTzG",
    "database": "pwf"
}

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
        self.llm = ChatOllama(model="llama3.2:latest")
        self.db = DatabaseManager()
        
    def generate_sql(self, question):
        template = """Generate SQL query for the question based on table/column analysis:
        - order_details contains order information
        - phase_details links to order_details via foreign key
        - part_mark links to phase_details via foreign key
        - fabrication links to part_mark via foreign key
        - Balance = part_mark.qty - fabrication.comp_qty (direct 1:1 subtraction)
        
        Example SQL for "Balance for order 00001, bld 01 phase 101, part_mark '1A'":
        SELECT 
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
        
        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | self.llm
        return chain.invoke({"question": question}).content
        
    def generate_response(self, question, query, result):
        template = """Convert SQL result to answer using this format:
        Question: {question}
        Result: {result}
        
        Response Template:
        For order [order_id/job_number], building [bld] phase [phase], part_mark [value]:
        - Part Quantity: [qty]
        - Fabrication Completed: [comp_qty]
        - Individual Balance: [balance]
        """
        
        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | self.llm
        return chain.invoke({
            "question": question,
            "result": str(result)
        }).content

    def process_question(self, question):
        if not self.db.connect():
            return "Database connection failed"
            
        sql_query = self.generate_sql(question)
        print("Generated SQL:", sql_query)
        
        result = self.db.execute_query(sql_query)
        print("Query Result:", result)
        
        if not result:
            return "Error executing query"
            
        return self.generate_response(question, sql_query, result)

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