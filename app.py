# app.py
import streamlit as st
from rag_setup import BookVibeRAG
import os
from dotenv import load_dotenv

load_dotenv()

# Page config
st.set_page_config(
    page_title="Book Vibe Oracle",
    page_icon="📚",
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #FF6B6B;
        color: white;
    }
    .book-card {
        padding: 1.5rem;
        border-radius: 10px;
        background-color: #f0f2f6;
        margin-bottom: 1rem;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize RAG system
@st.cache_resource
def load_rag_system():
    """Load RAG system (cached so it only loads once)"""
    rag = BookVibeRAG()

    # Load existing vector store
    from langchain_chroma import Chroma
    from langchain_huggingface import HuggingFaceEmbeddings

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    rag.vector_store = Chroma(
        persist_directory="./chroma_db",
        embedding_function=embeddings
    )

    return rag

# Title
st.title("📚 Book Vibe Oracle")
st.markdown("*Find books that match your exact vibe, not just keywords*")

# Sidebar with examples
with st.sidebar:
    st.header("Example Queries")
    st.markdown("""
    Try searching for:
    - "unhinged women"
    - "dark academia vibes"
    - "books that feel like a Wes Anderson movie"
    - "sad but beautiful"
    - "funny but dark"
    - "cozy mystery"
    - "enemies to lovers"
    - "found family"
    - "morally grey characters"
    """)

    st.markdown("---")
    st.markdown("### How it works")
    st.markdown("""
    This uses semantic search to find books based on **vibes** and **themes**,
    not just keywords. It searches through 150 books and their reviews to find
    the perfect match.
    """)

# Main interface
rag = load_rag_system()

# Search input
query = st.text_input(
    "What vibe are you looking for?",
    placeholder="e.g., 'books with the same energy as My Year of Rest and Relaxation'"
)

# Number of results
num_results = st.slider("Number of recommendations", 1, 10, 5)

# Search button
if st.button("🔮 Find Books") or query:
    if query:
        with st.spinner("Searching through the vibes..."):
            try:
                results = rag.get_book_recommendations(query, num_books=num_results)

                st.success(f"Found {len(results)} matching books!")

                # Display results
                for i, book in enumerate(results, 1):
                    with st.container():
                        col1, col2 = st.columns([3, 1])

                        with col1:
                            st.markdown(f"### {i}. {book['title']}")
                            st.markdown(f"**by {book['author']}**")
                            st.markdown(f"⭐ {book['rating']}")

                            if book['categories']:
                                st.markdown(f"*{book['categories']}*")

                            # Show matching content preview
                            if book['matching_content']:
                                with st.expander("Why this matches"):
                                    for j, content in enumerate(book['matching_content'][:2], 1):
                                        st.markdown(f"**Match {j}:**")
                                        st.text(content[:400] + "...")

                        with col2:
                            st.markdown(f"[View on Goodreads]({book['url']})")

                        st.markdown("---")

            except Exception as e:
                st.error(f"Error: {str(e)}")
    else:
        st.warning("Please enter a search query!")

# Footer
st.markdown("---")
st.markdown("*Built with LangChain, HuggingFace, and Streamlit*")
