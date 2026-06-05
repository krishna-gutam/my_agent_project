import subprocess
import os
from langchain_core.tools import tool
from rich.panel import Panel
from rich.syntax import Syntax
from rich.prompt import Prompt

from config import console, GLOBAL_REGISTRY_PATH
from core.utils import clear_input_buffer

@tool
async def load_skill(skill_id: str, justification: str) -> str:
    """Dynamically load deep rule configurations into the operational window."""
    console.print(f"[yellow][Agent is loading skill]:[/yellow] {skill_id}")
    console.print(f"[bold blue]Justification:[/bold blue] {justification}")
    try:
        clean_id = os.path.basename(skill_id)
        rules_path = GLOBAL_REGISTRY_PATH / clean_id / "rules.md"

        if not rules_path.exists():
            return f"FAILURE: Target skill module '{clean_id}' does not exist in registry."

        return f"SUCCESS: Rules for '{clean_id}' have been loaded in the System prompt."
    except Exception as e:
        return f"FAILURE: Skill workflow aborted. Details: {str(e)}"

@tool
async def run_command(command: str, explanation: str) -> str:
    """Executes a linux shell command."""
    console.print(f"[yellow][Agent wants to run command]:[/yellow] {command}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")
    console.print("[bold yellow]Options: (y)es, (n)o, (r)eason[/bold yellow]")

    clear_input_buffer()
    choice = Prompt.ask("[red]Allow execution?[/red]", choices=["y", "n", "r"], default="n")
    
    if choice == "n": return "ACTION_DENIED_BY_USER"
    elif choice == "r":
        reason = Prompt.ask("[yellow]Enter reason for denial[/yellow]")
        return f"FEEDBACK by the user: {reason}"
        
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        console.print(Panel(Syntax(result.stdout.strip(), "python", theme="monokai", line_numbers=True), title="[bold red]CMD Output[/bold red]"))
        return result.stdout.strip() or "Execution successful."
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Error running command:[/red] {e.stderr.strip()}")
        return f"Error: {e.stderr.strip()}"
