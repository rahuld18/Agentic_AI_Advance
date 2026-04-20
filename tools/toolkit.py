import sqlite3
import json
import logging
from typing import Dict, Any, List, Optional
from langchain.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger("Sentinel.Tools")

# --- Structured Schemas (Topic 3: JSON Schema Design) ---

class SQLQuerySchema(BaseModel):
    query: str = Field(description="The SQLite SELECT query to execute. Only SELECT statements are allowed.")

class MockAPISchema(BaseModel):
    endpoint: str = Field(description="The mock endpoint to fetch from (e.g., /users, /orders).")
    params: Optional[Dict[str, str]] = Field(default=None, description="Optional query parameters.")

class NotificationSchema(BaseModel):
    channel: str = Field(description="The channel to send message to (Slack/WhatsApp).")
    message: str = Field(description="The text content of the message.")
    recipient: str = Field(description="The name or ID of the recipient.")

# --- Tool Implementations ---

@tool("sql_query", args_schema=SQLQuerySchema)
def sql_query(query: str) -> str:
    """
    Topic 3: Custom Tools - Database Query Agent.
    Executes a SELECT query on the local SQLite database.
    """
    # Security Check (Moved to scanner but reinforced here)
    if not query.strip().lower().startswith("select"):
        return "Error: Only SELECT queries are permitted for safety reasons."
    
    try:
        conn = sqlite3.connect("data/business_data.db")
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        results = [dict(zip(columns, row)) for row in rows]
        conn.close()
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Database Error: {str(e)}"

@tool("fetch_from_api", args_schema=MockAPISchema)
def fetch_from_api(endpoint: str, params: Optional[Dict[str, str]] = None) -> str:
    """
    Topic 3: Custom Tools - Internal API Caller.
    Fetches data from a mock internal API.
    """
    # Mock data store
    mock_db = {
        "/users": [{"id": 1, "name": "Alice", "role": "Admin"}, {"id": 2, "name": "Bob", "role": "User"}],
        "/orders": [{"id": 101, "item": "Laptop", "status": "Shipped"}, {"id": 102, "item": "Mouse", "status": "Pending"}]
    }
    
    data = mock_db.get(endpoint, {"error": "Endpoint not found"})
    logger.info(f"Mock API called: {endpoint}")
    return json.dumps(data, indent=2)

@tool("send_notification", args_schema=NotificationSchema)
def send_notification(channel: str, message: str, recipient: str) -> str:
    """
    Topic 3: Custom Tools - Slack/WhatsApp automation.
    Sends a simulated message to a specified channel.
    """
    # Simulation logic
    log_msg = f"NOTIFICATION [{channel.upper()}] to {recipient}: {message}"
    print(f"\n>>> {log_msg} <<<\n")
    logger.info(log_msg)
    return f"Successfully sent {channel} message to {recipient}."

# --- Helper to initialize mock business data ---
def init_mock_db():
    import os
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect("data/business_data.db")
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS inventory (id INTEGER, item TEXT, stock INTEGER)")
    cursor.execute("DELETE FROM inventory") # Reset
    cursor.executemany("INSERT INTO inventory VALUES (?, ?, ?)", [
        (1, "MacBook Pro", 15),
        (2, "iPad Air", 42),
        (3, "iPhone 15", 8)
    ])
    conn.commit()
    conn.close()

# Export a list of all tools
from vision.processor import vision_engine
sentinel_toolkit = [sql_query, fetch_from_api, send_notification, vision_engine.get_vision_tool()]

if __name__ == "__main__":
    init_mock_db()
    print("Testing SQL Tool:", sql_query("SELECT * FROM inventory WHERE stock < 10"))
    print("Testing API Tool:", fetch_from_api("/users"))
    print("Testing Notify Tool:", send_notification("Slack", "Stock is low!", "Ops Team"))
