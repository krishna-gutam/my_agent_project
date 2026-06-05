from langchain_mcp_adapters.client import MultiServerMCPClient
from config import console, MCP_SERVER_CONFIG

async def get_mcp_tools() -> list:
    """Initializes the MultiServer MCP client and fetches remote tools."""
    mcp_tools = []
    
    if not MCP_SERVER_CONFIG:
        console.print("[dim]No MCP servers configured in MCP_SERVER_CONFIG.[/dim]")
        return mcp_tools

    console.print("[dim]Connecting to external MCP servers...[/dim]")
    try:
        mcp_client = MultiServerMCPClient(MCP_SERVER_CONFIG)
        mcp_tools = await mcp_client.get_tools()
        
        if mcp_tools:
            console.print(f"[bold green]Successfully loaded {len(mcp_tools)} tool(s) from MCP servers.[/bold green]")
            
    except Exception as e:
        console.print(f"[red]Failed to initialize MCP servers: {str(e)}[/red]")
        
    return mcp_tools