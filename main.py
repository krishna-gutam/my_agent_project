import os
import sys
import uuid
import asyncio
from prompt_toolkit import PromptSession
from prompt_toolkit.styles import Style
from rich.panel import Panel
from rich.markdown import Markdown
from langchain_core.messages import HumanMessage, RemoveMessage

# Internal module imports
from config import console, GLOBAL_REGISTRY_PATH
from core.llm import llm
from core.utils import sanitize_content, get_token_count
from agent.graph import create_agent_app, ActionDeniedException
from tools.mcp_manager import get_mcp_tools

async def async_main():
    style = Style.from_dict({'prompt': 'ansigreen bold'})
    
    console.print("[bold blue]LangGraph + MCP Coding Agent initialized.[/bold blue]")
    console.print(f"[green]Using current directory: {os.getcwd()}[/green]")
    console.print(f"[green]Skills registry path: {GLOBAL_REGISTRY_PATH.resolve()}[/green]")

    # Fetch MCP Tools
    mcp_tools = await get_mcp_tools()

    # Build graph app
    app, all_tools = create_agent_app(mcp_tools)

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    session = PromptSession()

    while True:
        try:
            user_input = await session.prompt_async('\nYou: ', style=style, multiline=False)
        except (EOFError, KeyboardInterrupt): 
            break

        # --- Commands Parsing ---
        if user_input.lower().startswith("/mdl"):
            parts = user_input.split()
            if len(parts) > 1:
                llm.model = parts[1]
                console.print(f"[magenta][System]: Model set to {llm.model}[/magenta]")
            else:
                console.print(f"[magenta][System]: Current Model: {llm.model}[/magenta]")
            continue
            
        if user_input.lower() == "/hlp":
            help_text = """
                [bold cyan]Available Commands:[/bold cyan]
                [bold green]/mdl[/bold green]       - Set LLM model
                [bold green]/hlp[/bold green]       - Show this help message
                [bold green]/sts[/bold green]       - Show current session status
                [bold green]/tmp[/bold green]       - Set LLM temperature
                [bold green]/clr[/bold green]       - Clear chat history and start a new session
                [bold green]/clear[/bold green]     - Clear the console screen
                [bold green]/undo[/bold green]      - Undo the last AI response (e.g., '/undo' or '/undo 2')
                [bold green]/rld[/bold green]       - Reload the application
                [bold green]/ls[/bold green]        - List files in current directory
                [bold green]exit[/bold green]       - Quit the application
            """
            console.print(Panel(help_text, title="Help Menu", border_style="cyan"))
            continue
            
        if user_input.lower() == "/sts":
            current_state = app.get_state(config)
            messages = current_state.values.get("messages", [])
            active_skills = current_state.values.get("active_skills", [])
            console.print(f"[magenta][System]: Current thread ID: {thread_id}[/magenta]")
            console.print(f"[magenta][System]: Message count: {len(messages)}[/magenta]")
            console.print(f"[magenta][System]: Current Temperature: {llm.temperature}[/magenta]")
            console.print(f"[magenta][System]: Total Loaded Tools: {len(all_tools)}[/magenta]")
            console.print(f"[magenta][System]: Active Skills: {', '.join(active_skills) if active_skills else 'None'}[/magenta]")
            token_count = get_token_count(llm, messages)
            console.print(f"[magenta][System]: Total Conversation Tokens: {token_count}[/magenta]")
            continue
            
        if user_input.lower().startswith("/tmp"):
            parts = user_input.split()
            if len(parts) > 1:
                try:
                    llm.temperature = float(parts[1])
                    console.print(f"[magenta][System]: Temperature set to {llm.temperature}[/magenta]")
                except ValueError:
                    console.print("[red]Invalid temperature value. Please provide a number.[/red]")
            else:
                console.print(f"[magenta][System]: Current Temperature: {llm.temperature}[/magenta]")
            continue
            
        if user_input.lower() in ["exit", "quit"]: 
            break
            
        if user_input.lower() == "/clear":
            console.clear()
            continue
            
        if user_input.lower() == "/rld":
            console.print("[magenta][System]: Reloading application...[/magenta]")
            os.execv(sys.executable, ['python'] + sys.argv)
            
        if user_input.lower() == "/clr":
            thread_id = str(uuid.uuid4())
            config = {"configurable": {"thread_id": thread_id}}
            console.clear()
            console.print("[magenta][System]: Starting a new chat session...[/magenta]")
            continue
            
        if user_input.lower() == "/ls":
            from tools.file_ops import list_files
            result = await list_files.ainvoke({"explanation": "User explicitly requested directory listing", "path": "."})
            console.print(result)
            continue
            
        elif user_input.startswith("/msg"):
            current_state = app.get_state(config)
            messages = current_state.values.get("messages", [])
            console.print("[bold magenta]--- Conversation History ---[/bold magenta]")
            for i, msg in enumerate(messages):
                sender = type(msg).__name__
                content = getattr(msg, 'content', str(msg))
                console.print(f"[bold]{i}: {sender}[/bold]\n{sanitize_content(content)}\n" + "-"*20)
            continue

        elif user_input.startswith("/undo"):
            parts = user_input.split()
            if len(parts) > 1 and parts[1].startswith("-"):
                steps = abs(int(parts[1]))
                mode = "top"
            else:
                steps = int(parts[1]) if len(parts) > 1 else 1
                mode = "last"
            
            current_state = app.get_state(config)
            messages = current_state.values.get("messages", [])
            human_indices = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
            
            if not human_indices:
                console.print("[yellow]No history to undo.[/yellow]")
                continue
            
            messages_to_remove = []
            if mode == "top":
                undo_count = min(steps, len(human_indices))
                target_human_idx = human_indices[undo_count - 1]
                for msg in messages[:target_human_idx + 1]:
                    if hasattr(msg, 'id') and msg.id:
                        messages_to_remove.append(RemoveMessage(id=msg.id))
                console.print(f"[magenta][System]: Undid first {undo_count} turn(s).[/magenta]")
            else:
                undo_count = min(steps, len(human_indices))
                target_human_idx = human_indices[-undo_count]
                for msg in messages[target_human_idx:]:
                    if hasattr(msg, 'id') and msg.id:
                        messages_to_remove.append(RemoveMessage(id=msg.id))
                console.print(f"[magenta][System]: Undid last {undo_count} turn(s).[/magenta]")
            
            if messages_to_remove:
                app.update_state(config, {"messages": messages_to_remove})
            continue

        # --- Standard LLM Invocation ---
        try:
            final_state = await app.ainvoke({"messages": [HumanMessage(content=user_input)]}, config=config)
            
            last_message = final_state["messages"][-1]
            content_to_print = sanitize_content(last_message.content)
            ai_messages = [m for m in final_state["messages"] if isinstance(m, HumanMessage)]
            response_num = len(ai_messages)
            
            if content_to_print.strip():
                console.print(Panel(Markdown(content_to_print), title=f"[bold cyan]Agent [{response_num}][/bold cyan]", border_style="cyan"))
                
            token_count = get_token_count(llm, final_state["messages"])
            console.print(f"[dim]Total Conversation Tokens: {token_count}[/dim]")

        except (KeyboardInterrupt, asyncio.CancelledError):
            console.print("\n[bold red]Interrupted by user. Rewinding state...[/bold red]")
            try:
                current_state = app.get_state(config)
                messages = current_state.values.get("messages", [])
                messages_to_remove = []
                last_human_msg_index = -1
                for i in range(len(messages) - 1, -1, -1):
                    if isinstance(messages[i], HumanMessage):
                        last_human_msg_index = i
                        break
                if last_human_msg_index != -1:
                    for msg in messages[last_human_msg_index :]:
                        if hasattr(msg, 'id') and msg.id:
                            messages_to_remove.append(RemoveMessage(id=msg.id))
                if messages_to_remove:
                    app.update_state(config, {"messages": messages_to_remove})
            except Exception as e:
                console.print(f"[red]Failed to rewind state: {e}[/red]")
            continue

        except ActionDeniedException:
            console.print("\n[yellow]Action denied. Rewinding state...[/yellow]")
            try:
                current_state = app.get_state(config)
                messages = current_state.values.get("messages", [])
                messages_to_remove = []
                last_human_msg_index = -1
                
                for i in range(len(messages) - 1, -1, -1):
                    if isinstance(messages[i], HumanMessage):
                        last_human_msg_index = i
                        break
                        
                if last_human_msg_index != -1:
                    for msg in messages[last_human_msg_index:]:
                        if msg.id:
                            messages_to_remove.append(RemoveMessage(id=msg.id))
                            
                if messages_to_remove:
                    app.update_state(config, {"messages": messages_to_remove})
            except Exception as e:
                console.print(f"[red]Failed to rewind state:[/red] {str(e)}")

        except Exception as e:
            console.print(f"\n[bold red]An unexpected error occurred:[/bold red] {str(e)}")
            with open("error.log", "a") as f:
                f.write(f"{str(e)}\n")

if __name__ == "__main__":
    asyncio.run(async_main())
