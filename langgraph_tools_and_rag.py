# backend.py

from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from dotenv import load_dotenv
import sqlite3
import requests
import os

# RAG imports
from langchain_community.document_loaders import DirectoryLoader, TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

load_dotenv()

# -------------------
# 1. LLM
# -------------------
llm = ChatOpenAI(
    model="gpt-4o-mini",  # Using GPT-4o-mini for better tool calling
    temperature=0.7,
)

# -------------------
# 2. Tools
# -------------------
# Tools
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """
    Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}
        
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}




@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA') 
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=C9PE94QUEW9VWGFM"
    r = requests.get(url)
    return r.json()

# -------------------
# RAG Setup
# -------------------
def setup_rag_vectorstore(docs_directory: str = "./documents"):
    """
    Set up RAG system by loading documents, splitting them, and creating a vector store.
    Returns a retriever object.
    """
    # Create documents directory if it doesn't exist
    if not os.path.exists(docs_directory):
        os.makedirs(docs_directory)
        print(f"Created directory: {docs_directory}")
        print("Please add your documents (PDF, TXT files) to this directory for RAG to work.")
        return None
    
    # Check if directory has any documents
    files = os.listdir(docs_directory)
    if not files:
        print(f"No documents found in {docs_directory}. Please add documents for RAG.")
        return None
    
    try:
        documents = []
        
        # Load PDF files
        pdf_files = [f for f in files if f.endswith('.pdf')]
        for pdf_file in pdf_files:
            loader = PyPDFLoader(os.path.join(docs_directory, pdf_file))
            documents.extend(loader.load())
            print(f"Loaded PDF: {pdf_file}")
        
        # Load text files
        txt_files = [f for f in files if f.endswith('.txt')]
        for txt_file in txt_files:
            loader = TextLoader(os.path.join(docs_directory, txt_file))
            documents.extend(loader.load())
            print(f"Loaded TXT: {txt_file}")
        
        if not documents:
            print("No PDF or TXT files found in the documents directory.")
            return None
        
        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        splits = text_splitter.split_documents(documents)
        print(f"Split documents into {len(splits)} chunks")
        
        # Create embeddings and vector store
        embeddings = OpenAIEmbeddings()
        vectorstore = FAISS.from_documents(splits, embeddings)
        print("✓ RAG Vector store created successfully!")
        
        return vectorstore.as_retriever(search_kwargs={"k": 3})
    
    except Exception as e:
        print(f"Error setting up RAG: {e}")
        print("Note: Make sure you have a valid OPENAI_API_KEY in your .env file")
        return None

# Initialize RAG retriever
print("\n" + "="*50)
print("Initializing RAG System...")
print("="*50)
rag_retriever = setup_rag_vectorstore()
if rag_retriever:
    print("✓ RAG system is ready to use!")
else:
    print("⚠ RAG system not initialized. Add documents and valid API key.")
print("="*50 + "\n")

@tool
def search_documents(query: str) -> str:
    """
    Search through the company's internal document knowledge base for information about TechCorp.
    
    Use this tool when the user asks about:
    - Company information, products, or services
    - Employee benefits, policies, or perks
    - Company values, culture, or mission
    - Contact information or office locations
    - Any information that might be in internal company documents
    
    DO NOT use this tool for:
    - General knowledge questions
    - Current events or news
    - Real-time data like stock prices
    - Mathematical calculations
    
    Args:
        query: The search query describing what information to find in the documents
        
    Returns:
        Relevant document excerpts that answer the query
    """
    if rag_retriever is None:
        return "RAG system is not initialized. Please add documents to the './documents' directory."
    
    try:
        # Retrieve relevant documents
        retrieved_docs = rag_retriever.invoke(query)
        
        if not retrieved_docs:
            return "No relevant documents found for your query."
        
        # Format the results
        result = "Here are the relevant document excerpts:\n\n"
        for i, doc in enumerate(retrieved_docs, 1):
            result += f"[Document {i}]\n{doc.page_content}\n\n"
        
        return result
    except Exception as e:
        return f"Error searching documents: {str(e)}"



tools = [search_tool, get_stock_price, calculator, search_documents]
llm_with_tools = llm.bind_tools(tools)

# -------------------
# 3. State
# -------------------
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# -------------------
# 4. Nodes
# -------------------
SYSTEM_PROMPT = """You are a helpful AI assistant with access to several tools:

1. **search_documents**: Search internal company documents about TechCorp (employee benefits, company info, policies, etc.)
2. **DuckDuckGoSearchRun**: Search the web for current information
3. **get_stock_price**: Get real-time stock prices
4. **calculator**: Perform mathematical calculations

When a user asks about company information, employee benefits, policies, or anything related to TechCorp, 
ALWAYS use the search_documents tool first to find accurate information from the company's knowledge base.

Be concise and helpful in your responses. Always cite the source when using information from tools."""

def chat_node(state: ChatState):
    """LLM node that may answer or request a tool call."""
    messages = state["messages"]
    
    # Add system message if it's not already there
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

tool_node = ToolNode(tools)

# -------------------
# 5. Checkpointer
# -------------------
conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

# -------------------
# 6. Graph
# -------------------
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")

graph.add_conditional_edges("chat_node",tools_condition)
graph.add_edge('tools', 'chat_node')

chatbot = graph.compile(checkpointer=checkpointer)

# -------------------
# 7. Helper
# -------------------
def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)
