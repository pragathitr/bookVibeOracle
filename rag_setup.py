# rag_setup.py
import sys
import io
import json

# Fix Windows encoding (only for CLI, not Streamlit)
if sys.platform == 'win32' and not hasattr(sys.stdout, 'encoding') or (hasattr(sys.stdout, 'encoding') and sys.stdout.encoding != 'utf-8'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except:
        pass

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
import os
from dotenv import load_dotenv

load_dotenv()

class BookVibeRAG:
    def __init__(self):
        print("Loading embedding model (this may take a moment on first run)...")
        # Use free local HuggingFace embeddings
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self.vector_store = None
        print("Embedding model loaded!")

    def load_and_chunk_books(self, json_file="books_data.json"):
        """Load books and create document chunks"""
        print("Loading books...")

        with open(json_file, 'r', encoding='utf-8') as f:
            books = json.load(f)

        documents = []

        for book in books:
            title = book['title']
            author = book['author']
            rating = book['rating']
            categories = ', '.join(book.get('categories', []))

            # Create metadata
            metadata = {
                'title': title,
                'author': author,
                'rating': rating,
                'categories': categories,
                'url': book['url']
            }

            # Add Goodreads description as a document
            if book.get('description'):
                doc = Document(
                    page_content=f"Book: {title} by {author}\n\nDescription: {book['description']}",
                    metadata={**metadata, 'content_type': 'description'}
                )
                documents.append(doc)

            # Add Google description as separate document
            if book.get('google_description'):
                doc = Document(
                    page_content=f"Book: {title} by {author}\n\nDescription: {book['google_description']}",
                    metadata={**metadata, 'content_type': 'google_description'}
                )
                documents.append(doc)

            # Add each review as a separate document
            for i, review in enumerate(book.get('reviews', [])):
                if review and len(review) > 100:  # Filter out very short reviews
                    doc = Document(
                        page_content=f"Book: {title} by {author}\n\nReader Review: {review}",
                        metadata={**metadata, 'content_type': 'review', 'review_index': i}
                    )
                    documents.append(doc)

        print(f"Created {len(documents)} document chunks")
        return documents

    def create_vector_store(self, documents):
        """Create ChromaDB vector store"""
        print("Creating embeddings and vector store...")

        self.vector_store = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory="./chroma_db"
        )

        print("Vector store created!")
        return self.vector_store

    def load_vector_store(self):
        """Load existing vector store"""
        print("Loading existing vector store...")
        self.vector_store = Chroma(
            persist_directory="./chroma_db",
            embedding_function=self.embeddings
        )
        print("Vector store loaded!")
        return self.vector_store

    def search_books(self, query, k=5):
        """Search for books matching the vibe"""
        if not self.vector_store:
            raise ValueError("Vector store not initialized. Run create_vector_store first.")

        results = self.vector_store.similarity_search(query, k=k)
        return results

    def get_book_recommendations(self, vibe_query, num_books=5):
        """Get book recommendations based on vibe query"""
        print(f"Searching for: '{vibe_query}'")

        # Search for relevant chunks
        results = self.search_books(vibe_query, k=num_books * 3)

        # Group by book title
        books_dict = {}
        for doc in results:
            title = doc.metadata['title']
            if title not in books_dict:
                books_dict[title] = {
                    'title': title,
                    'author': doc.metadata['author'],
                    'rating': doc.metadata['rating'],
                    'categories': doc.metadata['categories'],
                    'url': doc.metadata['url'],
                    'matching_content': []
                }

            # Add snippet of matching content
            content_preview = doc.page_content[:300] + "..."
            books_dict[title]['matching_content'].append(content_preview)

        # Return top N unique books
        recommendations = list(books_dict.values())[:num_books]

        print(f"Found {len(recommendations)} matching books")
        return recommendations

if __name__ == "__main__":
    print("=" * 60)
    print("BOOK VIBE ORACLE - RAG Setup (Free Local Embeddings)")
    print("=" * 60)
    print()

    # Initialize RAG system (no API key needed!)
    rag = BookVibeRAG()

    # Load and chunk books
    documents = rag.load_and_chunk_books()

    # Create vector store
    rag.create_vector_store(documents)

    print("\n" + "=" * 60)
    print("RAG system ready! Testing with sample query...")
    print("=" * 60)

    # Test query
    test_query = "books with dark academia vibes"
    results = rag.get_book_recommendations(test_query)

    print(f"\nResults for: '{test_query}'")
    for i, book in enumerate(results, 1):
        print(f"\n{i}. {book['title']} by {book['author']}")
        print(f"   Rating: {book['rating']}")
        print(f"   Categories: {book['categories']}")
