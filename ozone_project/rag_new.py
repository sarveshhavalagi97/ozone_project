# main.py
import os
from dotenv import load_dotenv
from langchain_community.vectorstores import AstraDB
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.documents import Document
from db_new import fetch_joined_data  # Our modified version

# Load environment variables
load_dotenv()

# Get sensitive values from environment variables
GOOGLE_API_KEY = os.getenv('GOOGLEGEMINI_API')
if not GOOGLE_API_KEY:
    raise ValueError("Google API key not found in environment variables.")

# Get Astra DB details from environment variables
ASTRA_DB_API_ENDPOINT = os.getenv('ASTRA_DB_API_ENDPOINT', "https://default-endpoint.com")
ASTRA_DB_APPLICATION_TOKEN = os.getenv('ASTRA_DB_APPLICATION_TOKEN', "default_token")
ASTRA_DB_KEYSPACE = os.getenv('ASTRA_DB_KEYSPACE', "default_keyspace")

# Initialize models
gemini_embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro")

# Initialize AstraDB
vstore = AstraDB(
    embedding=gemini_embeddings,
    collection_name="construction_data_v2",
    api_endpoint=os.getenv("ASTRA_DB_API_ENDPOINT"),
    token=os.getenv("ASTRA_DB_APPLICATION_TOKEN"),
    namespace=os.getenv("ASTRA_DB_KEYSPACE"),
)

# Load and prepare data
def prepare_documents():
    df = fetch_joined_data()
    if df is None:
        raise ValueError("Failed to fetch data from database")
    
    documents = []
    for _, row in df.iterrows():
        content = f"""
        [Order ID] {row['order_id']}
        [Job Number] {row['job_number']}
        [Building] {row['bld']}
        [Phase] {row['phase']}
        [Part Description] {row['part_desc']}
        [Quantity] {row['qty']}
        [Completed Quantity] {row['comp_qty']}
        [Balance] {row['qty'] - row['comp_qty']}
        """
        metadata = {
            "order_id": str(row["order_id"]),
            "job_number": str(row["job_number"]),
            "bld": row["bld"],
            "phase": row["phase"],
            "part_desc": row["part_desc"]
        }
        documents.append(Document(page_content=content, metadata=metadata))
    
    vstore.add_documents(documents)
    print(f"Inserted {len(documents)} documents with balance calculations")

# Create retrieval chain
prompt_template = ChatPromptTemplate.from_template(""" 
Analyze this construction project data and answer the question:

CONTEXT:
{context}

QUESTION: {question}

FORMAT REQUIREMENTS:
1. Identify matching records using metadata filters
2. Show balance calculation as: Quantity - Completed Quantity = Balance
3. If multiple matches exist, list all relevant results
4. Final answer in bold at the end

ANSWER:
""")

retriever = vstore.as_retriever(search_kwargs={"k": 5})

chain = (
    {"context": retriever, "question": RunnablePassthrough()} 
    | prompt_template
    | llm
    | StrOutputParser()
)

if __name__ == "__main__":
    # Prepare documents first
    prepare_documents()
    
    # Example query
    question = ("For order_id 00001 or job_number 2001, "
                "bld 01, phase 101 and part_desc 'Mainframe BU' "
                "what is the Balance value?")
    
    result = chain.invoke(question)
    print("\nFINAL ANSWER:")
    print(result)
