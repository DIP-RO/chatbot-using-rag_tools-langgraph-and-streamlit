"""
Streamlit Frontend for LangGraph Chatbot with RAG System
========================================================
Features:
- Multi-threaded conversations
- RAG-powered document search
- Real-time streaming responses
- Tool usage visualization
- Conversation history management
"""

import streamlit as st
from langgraph_tools_and_rag import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import uuid

# =========================== Page Configuration ===========================
st.set_page_config(
    page_title="LangGraph RAG Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================== Custom CSS ===========================
st.markdown("""
<style>
    /* Main chat container */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
   
    
    /* Chat messages */
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    
    /* Tool status box */
    .stStatus {
        border-left: 4px solid #4CAF50;
    }
    
    /* Headers */
    h1 {
        color: #1f77b4;
        font-weight: 600;
    }
    
    h3 {
        color: #555;
        margin-top: 1rem;
    }
    
    /* Buttons */
    .stButton>button {
        width: 100%;
        border-radius: 0.25rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }
    
    /* Info boxes */
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #e3f2fd;
        border-left: 4px solid #2196F3;
        margin: 1rem 0;
    }
    
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #e8f5e9;
        border-left: 4px solid #4CAF50;
        margin: 1rem 0;
    }
    
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# =========================== Utilities ===========================
def generate_thread_id():
    return uuid.uuid4()

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id
    add_thread(thread_id)
    st.session_state["message_history"] = []

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    # Check if messages key exists in state values, return empty list if not
    messages = state.values.get("messages", [])
    
    # Convert to display format, filtering out ToolMessages
    display_messages = []
    for msg in messages:
        if isinstance(msg, (HumanMessage, AIMessage)):
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            if msg.content:  # Only add messages with content
                display_messages.append({"role": role, "content": msg.content})
    
    return display_messages

# ======================= Session Initialization ===================
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

add_thread(st.session_state["thread_id"])

# ============================ Sidebar ============================
st.sidebar.title("🤖 LangGraph Chatbot")
st.sidebar.markdown("---")

# New Chat Button
if st.sidebar.button("➕ New Chat", use_container_width=True):
    reset_chat()
    st.rerun()

# RAG System Status
st.sidebar.markdown("### 📚 RAG System")
try:
    from langgraph_tools_and_rag import rag_retriever
    if rag_retriever is not None:
        st.sidebar.success("✅ Active")
        st.sidebar.caption("Documents are loaded and ready for search")
    else:
        st.sidebar.warning("⚠️ Not Initialized")
        st.sidebar.caption("Add documents to ./documents/ folder")
except Exception as e:
    st.sidebar.error("❌ Error")
    st.sidebar.caption("Check backend configuration")

st.sidebar.markdown("---")

# Available Tools
st.sidebar.markdown("### 🛠️ Available Tools")
tools_info = {
    "🔍 Web Search": "Search the internet",
    "📄 Document Search": "Search uploaded documents",
    "🧮 Calculator": "Perform calculations",
    "📈 Stock Price": "Get stock quotes"
}
for tool, desc in tools_info.items():
    st.sidebar.markdown(f"**{tool}**")
    st.sidebar.caption(desc)

st.sidebar.markdown("---")

# Tips section
with st.sidebar.expander("💡 Tips for RAG Queries", expanded=False):
    st.markdown("""
    **To get better results from document search:**
    - Ask specific questions about document content
    - Examples:
      - "What benefits does TechCorp offer?"
      - "Tell me about TechCorp's values"
      - "What is TechCorp's contact information?"
    - The AI will automatically search documents when needed
    """)

st.sidebar.markdown("---")

# Conversation History
st.sidebar.markdown("### 💬 My Conversations")
for thread_id in st.session_state["chat_threads"][::-1]:
    if st.sidebar.button(str(thread_id)):
        st.session_state["thread_id"] = thread_id
        st.session_state["message_history"] = load_conversation(thread_id)
        st.rerun()

# ============================ Main UI ============================
st.title("🤖 LangGraph RAG Chatbot")
st.markdown("Ask me anything! I can search the web, calculate, check stock prices, and search through your documents.")
st.markdown("---")

# Render history
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Type here")

if user_input:
    # Show user's message
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    CONFIG = {
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata": {"thread_id": st.session_state["thread_id"]},
        "run_name": "chat_turn",
    }

    # Assistant streaming block
    with st.chat_message("assistant"):
        # Use a mutable holder so the generator can set/modify it
        status_holder = {"box": None, "tool_results": []}

        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):
                # Lazily create & update the SAME status container when any tool runs
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    tool_content = getattr(message_chunk, "content", "")
                    
                    # Store tool results for debugging
                    status_holder["tool_results"].append({
                        "tool": tool_name,
                        "content": tool_content
                    })
                    
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )
                    
                    # Show tool output inside the status box
                    with status_holder["box"]:
                        if tool_name == "search_documents":
                            st.info(f"📄 Found relevant documents")
                            with st.expander("View Retrieved Documents", expanded=False):
                                # Show full tool content with proper formatting
                                st.markdown(tool_content)
                        elif tool_name == "DuckDuckGoSearchRun":
                            st.info(f"🔍 Web search completed")
                            with st.expander("View Search Results", expanded=False):
                                st.markdown(tool_content[:1000] + "..." if len(tool_content) > 1000 else tool_content)
                        else:
                            st.caption(f"**{tool_name}** output:")
                            st.code(tool_content[:500] + "..." if len(tool_content) > 500 else tool_content)

                # Stream ONLY assistant tokens
                if isinstance(message_chunk, AIMessage):
                    content = message_chunk.content
                    if content:  # Only yield non-empty content
                        yield content

        ai_message = st.write_stream(ai_only_stream())

        # Finalize only if a tool was actually used
        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

    # Save assistant message
    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )
