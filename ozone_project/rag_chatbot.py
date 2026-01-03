# Import necessary libraries
import os
import mysql.connector
from getpass import getpass
from datasets import load_dataset
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader, UnstructuredPDFLoader
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.indexes import VectorstoreIndexCreator
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
import pandas as pd
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from dotenv import load_dotenv
from langchain_astradb import AstraDBVectorStore
from langchain.indexes import VectorstoreIndexCreator
from db_connect import fetch_data_from_mysql
# from db_new import fetch_joined_data
import math


# Load environment variables from .env file
load_dotenv()

# Get sensitive values from environment variables
GOOGLE_API_KEY = os.getenv('GOOGLEGEMINI_API')
if GOOGLE_API_KEY:
    os.environ["GOOGLEGEMINI_API"] = GOOGLE_API_KEY
else:
    raise ValueError("Google API key not found in environment variables.")


gemini_embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=GOOGLE_API_KEY)
llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro", google_api_key=GOOGLE_API_KEY)

# Get Astra DB details from environment variables
ASTRA_DB_API_ENDPOINT = os.getenv('ASTRA_DB_API_ENDPOINT', "https://default-endpoint.com")
ASTRA_DB_APPLICATION_TOKEN = os.getenv('ASTRA_DB_APPLICATION_TOKEN', "default_token")
ASTRA_DB_KEYSPACE = os.getenv('ASTRA_DB_KEYSPACE', "default_keyspace")

vstore = AstraDBVectorStore(
    embedding=gemini_embeddings,
    collection_name="multidoc_vector",
    api_endpoint=ASTRA_DB_API_ENDPOINT,
    token=ASTRA_DB_APPLICATION_TOKEN,
    namespace=ASTRA_DB_KEYSPACE,
)

retriever= vstore.as_retriever()
print('retriever',retriever)

context= retriever.invoke("For order_id 00001 or job_number 2001, "
                "bld 01, phase 101 and part_desc 'Mainframe BU' "
                "what is the Balance value?")
# print(context)

# Fetch the DataFrame from MySQL using the function in db_connect.py
df = fetch_data_from_mysql()

# Convert DataFrame rows to Documents
documents = []
for index, row in df.iterrows():
    # Create a Document for each row. Assuming we are using 'id' as a unique identifier.
    doc_content = str(row.to_dict())  # Convert row to a string representation (you can customize this).
    document = Document(page_content=doc_content, metadata={"id": row['id']})
    documents.append(document)

# Now add these documents to the vector store
inserted_ids = vstore.add_documents(documents)
print(inserted_ids)
print(f"\nInserted {len(inserted_ids)} documents.")

# Define prompt_template as a ChatPromptTemplate object
prompt_template = ChatPromptTemplate.from_template(
    """
    You are a helpful assistant that answers the question accurately based on the context below.
    Give the output or answer in the form of professional or standard report.
    If you don't know the answer, just say that you don't know, don't try to make up an answer.
    
    ROADMAP CONTEXT:
    {context}

    QUESTION: {question}

    YOUR ANSWER:"""
)

chain = (
    {"context": retriever, "question": RunnablePassthrough()}
    | prompt_template  # Now, prompt_template is a ChatPromptTemplate object
    | llm
    | StrOutputParser()
)

ans= chain.invoke("For order_id 00001 or job_number 2001, "
                "bld 01, phase 101 and part_desc 'Mainframe BU' "
                "what is the Balance value?")
print('-----answer-----', ans)




