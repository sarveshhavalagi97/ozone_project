# Import required libraries
import mysql.connector
from groq import Groq

# Step 1: Connect to MySQL Database
# def connect_to_mysql():
#     conn = mysql.connector.connect(
#         host="127.0.0.1:3306",
#         user="root",
#         password="Parthi@2025",
#         database="ozone"
#     )
#     return conn

import mysql.connector

def connect_to_mysql():
    try:
        conn = testsql.connector.connect(
            host="127.0.0.1:3306",
            user="root",
            password="Parthi@2025",
            database="ozone"
        )
        print("Successfully connected to the MySQL database!")  # Debugging
        return conn
    except testsql.connector.Error as err:
        print(f"Error connecting to MySQL: {err}")  # Debugging
        return None

# Step 2: Set Up Groq API
groq_client = Groq(api_key="")

# Step 3: Predefined SQL Queries
# PREDEFINED_QUERIES = {
#     "order_details": "SELECT cust_name FROM order_details where id=1;"
#     # Add more queries as needed
# }

PREDEFINED_QUERIES = {
    # Fetch all data for a specific job number
    "fetch_job_details": "SELECT * FROM your_table_name WHERE job_number = {job_number};",

    # Fetch all data for a specific order ID
    "fetch_order_details": "SELECT * FROM your_table_name WHERE order_id = {order_id};",

    # Fetch all data for a specific customer email
    "fetch_customer_by_email": "SELECT * FROM your_table_name WHERE contact_mail_id = '{email}';",

    # Fetch all data for a specific customer name (contact_name)
    "fetch_customer_by_name": "SELECT * FROM your_table_name WHERE contact_name = '{name}';",

    # Fetch all data for a specific customer address
    "fetch_customer_by_address": "SELECT * FROM your_table_name WHERE cust_addr = '{address}';",

    # Fetch all data created on a specific date
    "fetch_data_by_created_date": "SELECT * FROM your_table_name WHERE DATE(created_on) = '{date}';",

    # Fetch all data updated on a specific date
    "fetch_data_by_updated_date": "SELECT * FROM your_table_name WHERE DATE(updated_on) = '{date}';",

    # Fetch all data with a specific version
    "fetch_data_by_version": "SELECT * FROM your_table_name WHERE version = {version};",
}

# Step 4: Interpret User Intent Using Groq API
# def interpret_user_intent(user_prompt):
#     # Use Groq's API to interpret the user's intent
#     response = groq_client.chat.completions.create(
#         model="qwen-2.5-32b",
#         messages=[
#             {"role": "system", "content": "You are a helpful assistant that interprets user prompts and maps them to predefined actions."},
#             {"role": "user", "content": f"""
#             Given the following user prompt, identify the intent and map it to one of the following predefined actions:
#             - order_details: Fetch the cust_name for id=1.
         

#             User Prompt: {user_prompt}

#             Intent:
#             """}
#         ],
#         max_tokens=100
#     )

#     # Extract the intent
#     intent = response.choices[0].message.content.strip()
#     return intent

def interpret_user_intent(user_prompt):
    # Use Groq's API to interpret the user's intent
    response = groq_client.chat.completions.create(
        model="qwen-2.5-32b",
        messages=[
            {"role": "system", "content": "You are a helpful assistant that interprets user prompts and maps them to predefined actions."},
            {"role": "user", "content": f"""
            Given the following user prompt, identify the intent and map it to one of the following predefined actions:
            - fetch_job_details: Fetch details for a specific job number.
            - fetch_order_details: Fetch details for a specific order ID.
            - fetch_customer_by_email: Fetch details for a specific customer email.
            - fetch_customer_by_name: Fetch details for a specific customer name.
            - fetch_customer_by_address: Fetch details for a specific customer address.
            - fetch_data_by_created_date: Fetch data created on a specific date.
            - fetch_data_by_updated_date: Fetch data updated on a specific date.
            - fetch_data_by_version: Fetch data with a specific version.

            User Prompt: {user_prompt}

            Intent:
            """}
        ],
        max_tokens=50
    )

    # Extract the intent
    intent = response.choices[0].message.content.strip()
    return intent

# Step 5: Fetch Data from MySQL
# def fetch_data_from_mysql(intent):
#     if intent not in PREDEFINED_QUERIES:
#         return "Error: Intent not recognized."

#     query = PREDEFINED_QUERIES[intent]
#     conn = connect_to_mysql()
#     cursor = conn.cursor()
#     cursor.execute(query)
#     result = cursor.fetchall()
#     cursor.close()
#     conn.close()
#     return result

def fetch_data_from_mysql(intent, **kwargs):
    if intent not in PREDEFINED_QUERIES:
        return "Error: Intent not recognized."

    # Get the SQL query template from PREDEFINED_QUERIES
    query_template = PREDEFINED_QUERIES[intent]

    # Format the query with the provided keyword arguments
    query = query_template.format(**kwargs)

    # Execute the query
    conn = connect_to_mysql()
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        result = cursor.fetchall()
        return result
    except Exception as e:
        return f"Error executing query: {str(e)}"
    finally:
        cursor.close()
        conn.close()

# Step 6: RAG Chatbot
# def rag_chatbot(user_prompt):
#     # Interpret the user's intent
#     intent = interpret_user_intent(user_prompt)
#     print(f"Interpreted Intent: {intent}")  # For debugging

#     # Fetch data from MySQL
#     try:
#         data = fetch_data_from_mysql(intent)
#         return data
#     except Exception as e:
#         return f"Error fetching data: {str(e)}"

def rag_chatbot(user_prompt):
    # Interpret the user's intent
    intent = interpret_user_intent(user_prompt)
    print(f"Interpreted Intent: {intent}")  # For debugging

    # Extract parameters from the user's prompt
    if intent == "fetch_job_details":
        job_number = input("Please enter the job number: ")  # Example: 1001
        data = fetch_data_from_mysql(intent, job_number=job_number)
    elif intent == "fetch_order_details":
        order_id = input("Please enter the order ID: ")  # Example: 00001
        data = fetch_data_from_mysql(intent, order_id=order_id)
    elif intent == "fetch_customer_by_email":
        email = input("Please enter the customer email: ")  # Example: lulu@gmail.com
        data = fetch_data_from_mysql(intent, email=email)
    elif intent == "fetch_customer_by_name":
        name = input("Please enter the customer name: ")  # Example: 7809886
        data = fetch_data_from_mysql(intent, name=name)
    elif intent == "fetch_customer_by_address":
        address = input("Please enter the customer address: ")  # Example: Bangalore
        data = fetch_data_from_mysql(intent, address=address)
    elif intent == "fetch_data_by_created_date":
        date = input("Please enter the created date (YYYY-MM-DD): ")  # Example: 2025-03-06
        data = fetch_data_from_mysql(intent, date=date)
    elif intent == "fetch_data_by_updated_date":
        date = input("Please enter the updated date (YYYY-MM-DD): ")  # Example: 2025-03-06
        data = fetch_data_from_mysql(intent, date=date)
    elif intent == "fetch_data_by_version":
        version = input("Please enter the version: ")  # Example: 1
        data = fetch_data_from_mysql(intent, version=version)
    else:
        data = "Sorry, I don't have the information to answer that question."

    return data

# Step 7: Chat Interface
def chat():
    print("Welcome to the RAG Chatbot! Type 'exit' to end the conversation.")
    while True:
        user_input = input("You: ")
        if user_input.lower() == "exit":
            print("Goodbye!")
            break
        response = rag_chatbot(user_input)
        print(f"Bot: {response}")

# Step 8: Run the Chatbot
if __name__ == "__main__":
    chat()