import random
import sqlite3
from mcp.server.fastmcp import FastMCP

# --- 1. MOCK DATABASE SETUP (In-Memory) ---
# We create a fresh DB in RAM every time the server starts
conn = sqlite3.connect(":memory:", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE users (id INT, name TEXT, role TEXT, active BOOLEAN)")
cursor.execute("INSERT INTO users VALUES (1, 'Alice', 'Admin', 1)")
cursor.execute("INSERT INTO users VALUES (2, 'Bob', 'User', 1)")
cursor.execute("INSERT INTO users VALUES (3, 'Charlie', 'User', 0)")
conn.commit()



# --- 2. MCP SERVER SETUP ---
mcp = FastMCP("SuperAgent")

# Tool 1: Add Numbers
@mcp.tool()
def add_numbers(a: int, b: int) -> int:
    """Adds two numbers together."""
    return a + b

# Tool 2: Get Weather
@mcp.tool()
def get_weather(city: str) -> str:
    """Mocks getting the weather for a city."""
    temp = random.randint(-10, 40)
    
    if temp < 0:
        weather = "freezing cold"
    elif temp < 10:
        weather = "cold and cloudy"
    elif temp < 20:
        weather = "cool and partly cloudy"
    elif temp < 25:
        weather = "pleasant and sunny"
    elif temp < 30:
        weather = "warm and sunny"
    else:
        weather = "hot and very sunny"
    
    return f"The weather in {city} is {weather} with {temp}°C"

# ==========================================
# 📊 DOMAIN 2: DATABASE ANALYST
# ==========================================

# --- RESOURCE: The "Menu" ---
# The LLM reads this to know what tables exist before writing SQL
@mcp.resource("db://schema")
def get_schema() -> str:
    """Returns the schema of the in-memory database."""
    return """
    TABLE: users
    COLUMNS:
    - id (INT)
    - name (TEXT)
    - role (TEXT)
    - active (BOOLEAN)
    """

# --- TOOL: The "Knife" ---
# The LLM uses this to actually fetch data
@mcp.tool()
def query_db(sql: str) -> str:
    """Runs a SQL query on the user database."""
    # Security warning: In real life, never let LLMs run raw SQL without limits!
    try:
        results = cursor.execute(sql).fetchall()
        return f"Query Results: {results}"
    except Exception as e:
        return f"SQL Error: {e}"

# --- PROMPT: The "Recipe" ---
# This teaches the LLM the correct order of operations
@mcp.prompt()
def analyze_user_activity(role: str) -> str:
    """Template for analyzing users by their role."""
    return f"""
    TASK: Analyze the activity of users with role '{role}'.
    
    INSTRUCTIONS:
    1. FIRST, read the resource 'db://schema' to check column names.
    2. SECOND, use the tool 'query_db' to select users where role='{role}'.
    3. FINALLY, report the names of the active users.
    """

# 3. Run the server
if __name__ == "__main__":
    mcp.run()
