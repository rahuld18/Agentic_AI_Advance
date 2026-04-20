import os
import sqlite3
import datetime
import logging
from typing import List, Dict, Optional
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain.docstore.document import Document

logger = logging.getLogger("Sentinel.Memory")

class MemoryManager:
    """
    Topic 4: Memory Systems.
    Implements a Hybrid Memory architecture:
    1. Short-term: Conversational context (volatile).
    2. Long-term: Vector DB (RAG) for facts/documents.
    3. Episodic: SQL DB for history of past task results and reflections.
    """
    def __init__(self, db_path: str = "data/episodic.db", vector_path: str = "data/faiss_index"):
        self.db_path = db_path
        self.vector_path = vector_path
        self.short_term: List[Dict[str, str]] = []
        
        # Initialize SQLite for Episodic Memory
        self._init_sqlite()
        
        # Initialize Embeddings for Vector Memory
        self.embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
        self.vector_store: Optional[FAISS] = self._load_vector_store()

    def _init_sqlite(self):
        """Creates the episodic memory table if it doesn't exist."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                task TEXT,
                outcome TEXT,
                reflection TEXT,
                success_score REAL
            )
        ''')
        conn.commit()
        conn.close()

    def _load_vector_store(self) -> Optional[FAISS]:
        """Loads existing FAISS index or returns None."""
        if os.path.exists(self.vector_path):
            try:
                return FAISS.load_local(
                    self.vector_path, 
                    self.embeddings, 
                    allow_dangerous_deserialization=True
                )
            except Exception as e:
                logger.error(f"Error loading FAISS: {e}")
        return None

    # --- Short-term Memory ---
    def add_to_short_term(self, role: str, content: str):
        self.short_term.append({"role": role, "content": content})
        # Keep only last 10 turns (Topic 4: Context Compression)
        if len(self.short_term) > 20:
            self.short_term = self.short_term[-20:]

    def get_short_term_context(self) -> str:
        return "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in self.short_term])

    # --- Long-term (Vector) Memory ---
    def add_documents(self, texts: List[str]):
        """Adds knowledge to the vector store (Topic 4: Vector DB)."""
        docs = [Document(page_content=t) for t in texts]
        if self.vector_store:
            self.vector_store.add_documents(docs)
        else:
            self.vector_store = FAISS.from_documents(docs, self.embeddings)
        self.vector_store.save_local(self.vector_path)

    def search_long_term(self, query: str, k: int = 3) -> List[str]:
        """Retrieves relevant factual context (Topic 4: Retrieval Strategies)."""
        if not self.vector_store:
            return []
        results = self.vector_store.similarity_search(query, k=k)
        return [doc.page_content for doc in results]

    # --- Episodic Memory ---
    def add_episode(self, task: str, outcome: str, reflection: str, score: float):
        """Stores a task 'experience' for future reflection (Topic 4: Episodic Memory)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO episodes (timestamp, task, outcome, reflection, success_score)
            VALUES (?, ?, ?, ?, ?)
        ''', (datetime.datetime.now().isoformat(), task, outcome, reflection, score))
        conn.commit()
        conn.close()
        logger.info(f"New Episode Recorded: {task[:50]}...")

    def get_past_experiences(self, limit: int = 5) -> List[Dict]:
        """Retrieves history of past similar successes/failures."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM episodes ORDER BY timestamp DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def clear_all(self):
        """Used for benchmark resets."""
        self.short_term = []
        if os.path.exists(self.db_path): os.remove(self.db_path)
        # Vector cleanup is more complex, usually not needed for episodic resets.

if __name__ == "__main__":
    # Test Memory Manager
    mem = MemoryManager(db_path="data/test_episodic.db", vector_path="data/test_vector")
    mem.add_to_short_term("user", "Hello agent!")
    mem.add_to_short_term("assistant", "Hello! How can I help?")
    
    mem.add_documents(["The Sentinel is an advanced AI system built on Gemini."])
    print("Long term search:", mem.search_long_term("What is Sentinel?"))
    
    mem.add_episode("Test Task", "Success", "Retry worked after backoff.", 0.95)
    print("Past episodes:", mem.get_past_experiences())
