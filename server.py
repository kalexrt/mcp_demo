import json
import logging
import sqlite3

# Import FastMCP - the high-level MCP server API
from mcp.server.fastmcp import FastMCP

# Configure module logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define available models
AVAILABLE_MODELS = ["gpt-4", "llama-3-70b", "claude-3-sonnet"]

# Create an MCP server
mcp = FastMCP("Python MCP Demo Server")


# Define a tool for generating completions
@mcp.tool()
def completion(
    model: str, prompt: str, temperature: float = 0.7, max_tokens: int = 100
) -> str:
    """Generate completions using AI models

    Args:
        model: The AI model to use for completion
        prompt: The prompt text to complete
        temperature: Sampling temperature (0.0 to 1.0)
        max_tokens: Maximum number of tokens to generate
    """
    # Validate model
    if model not in AVAILABLE_MODELS:
        raise ValueError(f"Model {model} not supported")

    # In a real implementation, this would call an AI model
    # Here we provide a more comprehensive mock response based on the prompt
    logging.info(
        f"Processing completion request for model: {model} with temperature: {temperature}"
    )

    # Return different responses based on common prompts
    if "meaning of life" in prompt.lower():
        completion_text = "The meaning of life is a philosophical question that has been debated throughout human history. According to Douglas Adams in 'The Hitchhiker's Guide to the Galaxy', the answer is simply '42'. However, many philosophers suggest that the meaning of life is something each person must discover for themselves through their own experiences, values, and beliefs."
    elif "hello" in prompt.lower() or "hi" in prompt.lower():
        completion_text = "Hello! I'm a simulated AI response from the MCP server example. How can I help you today?"
    elif "who are you" in prompt.lower():
        completion_text = f"I'm a mock {model} model response from the Model Context Protocol (MCP) Python sample implementation. I'm not actually using {model}, just simulating how it would respond in a real MCP server."
    else:
        completion_text = f"This is a simulated response to your prompt about '{prompt[:30]}...' from model {model}. In a real implementation, you would get an actual AI-generated completion here."

    # Return the response
    return completion_text


# Define a calculator tool to add two numbers
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers together

    Args:
        a: First number
        b: Second number

    Returns:
        The sum of the two numbers
    """
    logger.info(f"Adding {a} and {b}")
    return a + b


# Define a models resource to expose available AI models
@mcp.resource("models://")
def get_models() -> str:
    """Get information about available AI models"""
    logger.info("Retrieving available models")
    models_data = [
        {
            "id": "gpt-4",
            "name": "GPT-4",
            "description": "OpenAI's GPT-4 large language model",
        },
        {
            "id": "llama-3-70b",
            "name": "LLaMA 3 (70B)",
            "description": "Meta's LLaMA 3 with 70 billion parameters",
        },
        {
            "id": "claude-3-sonnet",
            "name": "Claude 3 Sonnet",
            "description": "Anthropic's Claude 3 Sonnet model",
        },
    ]

    return json.dumps({"models": models_data})


# Define a greeting resource that dynamically constructs a personalized greeting
@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    """Return a greeting for the given name

    Args:
        name: The name to greet

    Returns:
        A personalized greeting message
    """
    import urllib.parse

    # Decode URL-encoded name
    decoded_name = urllib.parse.unquote(name)
    logger.info(f"Generating greeting for {decoded_name}")
    return f"Hello, {decoded_name}!"


# Initialize SQLite database with sample data
def init_sample_database():
    """Initialize a sample SQLite database with demo data"""
    db_path = "demo.db"

    # Create connection and tables
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            age INTEGER,
            department TEXT,
            created_date TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create projects table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'active',
            owner_id INTEGER,
            created_date TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (owner_id) REFERENCES users (id)
        )
    """)

    # Insert sample data if tables are empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        sample_users = [
            ("Alice Johnson", "alice@example.com", 28, "Engineering"),
            ("Bob Smith", "bob@example.com", 32, "Marketing"),
            ("Carol Brown", "carol@example.com", 25, "Design"),
            ("David Wilson", "david@example.com", 35, "Engineering"),
            ("Eva Davis", "eva@example.com", 29, "Data Science"),
        ]
        cursor.executemany(
            "INSERT INTO users (name, email, age, department) VALUES (?, ?, ?, ?)",
            sample_users,
        )

        sample_projects = [
            ("Web Platform", "Main company website redesign", "active", 1),
            ("Mobile App", "Customer mobile application", "in-progress", 4),
            ("Analytics Dashboard", "Internal analytics tool", "completed", 5),
            ("Marketing Campaign", "Q4 marketing automation", "active", 2),
            ("User Research", "Customer behavior analysis", "in-progress", 3),
        ]
        cursor.executemany(
            "INSERT INTO projects (name, description, status, owner_id) VALUES (?, ?, ?, ?)",
            sample_projects,
        )

    conn.commit()
    conn.close()
    logger.info(f"Sample database initialized at {db_path}")
    return db_path


# Define a database resource for querying user data
@mcp.resource("database://users")
def get_users() -> str:
    """Get all users from the database

    Returns:
        JSON string containing user data
    """
    logger.info("Querying users from database")

    # Initialize database if it doesn't exist
    db_path = init_sample_database()

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        cursor = conn.cursor()

        # Execute SELECT query
        cursor.execute("""
            SELECT id, name, email, age, department, created_date 
            FROM users 
            ORDER BY name
        """)

        # Fetch all results and convert to list of dictionaries
        users = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return json.dumps(
            {
                "users": users,
                "count": len(users),
                "query": "SELECT id, name, email, age, department, created_date FROM users ORDER BY name",
            }
        )

    except Exception as e:
        logger.error(f"Database error: {e}")
        return json.dumps({"error": str(e), "users": [], "count": 0})


# Define a parameterized database resource for querying by department
@mcp.resource("database://users/department/{dept}")
def get_users_by_department(dept: str) -> str:
    """Get users filtered by department

    Args:
        dept: Department name to filter by

    Returns:
        JSON string containing filtered user data
    """
    import urllib.parse

    decoded_dept = urllib.parse.unquote(dept)
    logger.info(f"Querying users from department: {decoded_dept}")

    # Initialize database if it doesn't exist
    db_path = init_sample_database()

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Execute parameterized SELECT query
        cursor.execute(
            """
            SELECT id, name, email, age, department, created_date 
            FROM users 
            WHERE department = ? 
            ORDER BY name
        """,
            (decoded_dept,),
        )

        users = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return json.dumps(
            {
                "users": users,
                "count": len(users),
                "department": decoded_dept,
                "query": f"SELECT * FROM users WHERE department = '{decoded_dept}' ORDER BY name",
            }
        )

    except Exception as e:
        logger.error(f"Database error: {e}")
        return json.dumps({"error": str(e), "users": [], "count": 0})


# Define a projects database resource
@mcp.resource("database://projects")
def get_projects() -> str:
    """Get all projects with owner information

    Returns:
        JSON string containing project data with JOIN
    """
    logger.info("Querying projects with owner information")

    # Initialize database if it doesn't exist
    db_path = init_sample_database()

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Execute JOIN query to get projects with owner names
        cursor.execute("""
            SELECT 
                p.id, p.name, p.description, p.status, 
                p.created_date, u.name as owner_name, u.department as owner_department
            FROM projects p
            LEFT JOIN users u ON p.owner_id = u.id
            ORDER BY p.created_date DESC
        """)

        projects = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return json.dumps(
            {
                "projects": projects,
                "count": len(projects),
                "query": "SELECT p.*, u.name as owner_name FROM projects p LEFT JOIN users u ON p.owner_id = u.id",
            }
        )

    except Exception as e:
        logger.error(f"Database error: {e}")
        return json.dumps({"error": str(e), "projects": [], "count": 0})


# Define a prompt for code review
@mcp.prompt()
def review_code(code: str) -> str:
    """Provide a template for reviewing code

    Args:
        code: The code to review

    Returns:
        A prompt that asks the LLM to review the code
    """
    logger.info(f"Creating code review prompt for {len(code)} bytes of code")
    return f"Please review this code and provide feedback on best practices, potential bugs, and improvements:\n\n```\n{code}\n```"


if __name__ == "__main__":
    logger.info("MCP Server initialized")
    logger.info(f"Supported models: {', '.join(AVAILABLE_MODELS)}")

    # Run the server with stdio transport
    # This can be tested with one of these methods:
    # 1. Direct execution: python server.py
    # 2. MCP inspector: mcp dev server.py
    # 3. Install in Claude Desktop: mcp install server.py
    mcp.run()
