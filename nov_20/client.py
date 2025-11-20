import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# This is our "Mock LLM" logic
def mock_llm_decision(user_prompt, available_tools):
    print(f"\n🤖 [Mock LLM] Thinking about: '{user_prompt}'...")
    
    # Simple keyword matching 
    if "add" in user_prompt or "plus" in user_prompt:
        # The LLM 'decides' to use the add_numbers tool
        print(f"🤖 [Mock LLM] I should use the 'add_numbers' tool.")
        return {
            "tool_name": "add_numbers",
            "arguments": {"a": 10, "b": 5} # Hardcoded for demo simplicity
        }
    elif "weather" in user_prompt:
        print(f"🤖 [Mock LLM] I should use the 'get_weather' tool.")
        return {
            "tool_name": "get_weather",
            "arguments": {"city": "Kathmandu"}
        }
    elif "analyze" in user_prompt:
        print("🤖 [Mock LLM] This is a complex analysis task. Marking for special handling.")
        return {
            "tool_name": "analyze_workflow",
            "arguments": {"role": "Admin"}
        }

    print("🤖 [Mock LLM] No tools needed.")
    return None

async def handle_analyze_workflow(session, role="Admin"):
    """Handle the complex analyze workflow with prompts and resources"""
    print("🤖 [Mock LLM] Starting analysis workflow...")
    
    # 1. Get Prompt
    prompts = await session.list_prompts()
    print(f"🤖 [Mock LLM] Found prompt: 'analyze_user_activity'")
    
    # "Hydrate" the prompt with user input
    prompt_data = await session.get_prompt("analyze_user_activity", arguments={"role": role})
    instructions = prompt_data.messages[0].content.text
    print(f"   [Recipe Instructions]: \n   {instructions.strip().splitlines()[0]}...")

    # 2. Follow Recipe -> Get Resource
    print("🤖 [Mock LLM] Recipe Step 1: Check Schema Resource...")
    schema = await session.read_resource("db://schema")
    print(f"📄 [Resource] Read Schema: {schema.contents[0].text.strip().replace(chr(10), ', ')}")

    # 3. Follow Recipe -> Run Tool
    print("🤖 [Mock LLM] Recipe Step 2: I know the columns now. Running SQL Tool...")
    sql = "SELECT name FROM users WHERE role='Admin' AND active=1"
    print(f"   [SQL Generated]: {sql}")
    
    result = await session.call_tool("query_db", arguments={"sql": sql})
    print(f"✅ [Result] {result.content[0].text}")

async def run_demo():
    # 1. Define how to connect to the server (we run the python script directly)
    server_params = StdioServerParameters(
        command=sys.executable, # Use the current python interpreter
        args=["server.py"],     # Run our server script
    )

    # 2. Start the client session
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            
            # Step A: Handshake & Discovery
            await session.initialize()
            tools = await session.list_tools()
            print(f"🔌 Connected to MCP Server. Found tools: {[t.name for t in tools.tools]}")

            # Step B: The Loop (User Input -> Mock LLM -> MCP Tool Call)
            while True:
                query = input("\n👤 User (type 'exit' to quit): ")
                if query.lower() == "exit": break

                # --- MOCK LLM STEP ---
                decision = mock_llm_decision(query, tools)

                if decision:
                    if decision["tool_name"] == "analyze_workflow":
                        await handle_analyze_workflow(session, decision["arguments"]["role"])
                    else:
                        # --- MCP PROTOCOL STEP ---
                        print(f"⚡ [MCP Client] Calling tool: {decision['tool_name']}...")
                        
                        result = await session.call_tool(
                            decision["tool_name"],
                            arguments=decision["arguments"]
                        )
                    
                        print(f"✅ [Result] {result.content[0].text}")
                else:
                    print("🤖 [Mock LLM] I can answer this without tools (or I don't understand).")

if __name__ == "__main__":
    asyncio.run(run_demo())