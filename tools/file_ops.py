import os
import difflib
from rapidfuzz import fuzz
from langchain_core.tools import tool
from rich.panel import Panel
from rich.syntax import Syntax
from rich.prompt import Prompt
from rich.markdown import Markdown

from config import console
from core.utils import clear_input_buffer, sanitize_content
from core.llm import invoke_llm, llm

@tool
async def list_files(explanation: str, path: str = ".") -> str:
    """Lists all files in the directory recursively. Always explain why."""
    console.print(f"[yellow][Agent is listing files in]:[/yellow] {path}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")
    try:
        output = []
        file_count = 0
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ['.venv', '.git', '__pycache__', 'node_modules']]
            level = root.replace(path, '').count(os.sep)
            indent = ' ' * 4 * (level)
            output.append(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 4 * (level + 1)
            for f in files:
                output.append(f"{subindent}{f}")
                file_count += 1
                if file_count > 500:
                    output.append(f"{subindent}... (output truncated at 500 files to prevent overflow)")
                    return "\n".join(output)
        
        console.print(Panel(Syntax("\n".join(output), "python", theme="monokai", line_numbers=True), title="[bold red]List[/bold red]"))
        return "\n".join(output)
    except Exception as e:
        console.print(f"[red]Error listing files:[/red] {str(e)}")
        return f"Error listing files: {str(e)}"

@tool
async def read_files(path: str, query: str, explanation: str) -> str:
    """Reads a file and extracts relevant parts for the query."""
    console.print(f"[yellow]Path:[/yellow] {path}")
    console.print(f"[bold blue]Query:[/bold blue] {query}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_content = f.read()

        lines = raw_content.splitlines()
        numbered_content = "".join([f"{i + 1}: {line}\n" for i, line in enumerate(lines)])

        prompt = f"""You are a code analysis assistant.
Analyze the following file content and provide a summary of the structure relevant to the user's query.
Instead of returning the full code, return a list of sections in the format:
line(start:end) is about [description] 

Be more comprehensive in the description, providing both the structure and key snippets of code.

File Path: {path}
Query: {query}

Content:
{numbered_content}
"""
        response = await invoke_llm(llm, prompt)
        console.print(Panel(Markdown(sanitize_content(response.content)), title="[bold red]Read[/bold red]"))
        return sanitize_content(response.content)
    except Exception as e:
        return f"Error reading file: {str(e)}"

@tool
async def write_file(path: str, content: str, explanation: str) -> str:
    """Writes content to a file (overwrites existing or creates new)."""
    console.print(f"[yellow][Agent wants to write to]:[/yellow] {path}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")
    console.print(Panel(Syntax(content, "python", theme="monokai", line_numbers=True), title="[bold red]Content[/bold red]"))
    console.print("[bold yellow]Options: (y)es, (n)o, (r)eason[/bold yellow]")

    clear_input_buffer()
    choice = Prompt.ask("[red]Allow file write?[/red]", choices=["y", "n", "r"], default="n")
    
    if choice == "n": return "ACTION_DENIED_BY_USER"
    elif choice == "r":
        reason = Prompt.ask("[yellow]Enter reason for denial[/yellow]")
        return f"FEEDBACK by the user: {reason}"
        
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        console.print(f"Successfully wrote to {path}")
        return f"Successfully wrote to {path}"
    except Exception as e:
        console.print(f"[red]Error writing file:[/red] {str(e)}")
        return f"Error writing file: {str(e)}"

@tool
async def fetch_code(path: str, start_line: int, end_line: int, explanation: str) -> str:
    """Fetches code from a file between start_line and end_line (inclusive)."""
    console.print(f"[yellow]Path:[/yellow] {path}")
    console.print(f"[bold blue]Range:[/bold blue] {start_line}:{end_line}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        start = max(0, start_line - 1)
        end = min(len(lines), end_line)
        selected_lines = lines[start:end]
        console.print(Panel(Syntax("".join(selected_lines), "python", theme="monokai", line_numbers=True), title="[bold red]Fetched code[/bold red]"))
        return "".join(selected_lines)
    except Exception as e:
        return f"Error fetching code: {str(e)}"

@tool
async def apply_patch(file_path: str, intended_start_line: int, old_code: str, new_code: str, explanation: str) -> str:
    """Replaces old_code with new_code."""
    console.print(f"[yellow][Agent is applying patch to]:[/yellow] {file_path}")
    console.print(f"[bold blue]Explanation:[/bold blue] {explanation}")
    console.print(Panel(Syntax(sanitize_content(old_code), "python", theme="monokai", line_numbers=True), title="[bold red]Old code[/bold red]"))
    console.print(Panel(Syntax(sanitize_content(new_code), "python", theme="monokai", line_numbers=True), title="[bold red]New code[/bold red]"))
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        old_code_clean = sanitize_content(old_code)
        new_code_clean = sanitize_content(new_code)
        file_lines = content.splitlines()
        old_lines = old_code_clean.splitlines()
        new_lines = new_code_clean.splitlines()

        if not old_lines or not file_lines: return "Error: File or old_code is empty."
        if len(old_lines) > len(file_lines): return "Error: `old_code` block is larger than the file itself."

        window_size = len(old_lines)
        best_match_idx = -1
        highest_score = 0.0
        old_text = "\n".join(old_lines)

        for i in range(len(file_lines) - window_size + 1):
            window_lines = file_lines[i : i + window_size]
            window_text = "\n".join(window_lines)
            similarity = fuzz.ratio(old_text, window_text) / 100.0
            distance = abs((i + 1) - intended_start_line)
            distance_penalty = distance * 0.001
            final_score = similarity - distance_penalty

            if final_score > highest_score:
                highest_score = final_score
                best_match_idx = i

        if highest_score < 0.75:
            return f"Error: Could not find a close enough match. Best match was only {highest_score * 100:.1f}% similar at line {best_match_idx + 1}."

        start_idx = best_match_idx
        end_idx = start_idx + len(old_lines)
        new_content_lines = file_lines[:start_idx] + new_lines + file_lines[end_idx:]

        new_content = "\n".join(new_content_lines)
        if content.endswith("\n") or content.endswith("\r\n"): new_content += "\n"

        diff = difflib.unified_diff(content.splitlines(), new_content.splitlines(), fromfile='original', tofile='proposed', lineterm='')
        diff_text = "\n".join(list(diff))
        
        if diff_text:
            console.print("[bold yellow]Proposed Changes (Diff):[/bold yellow]")
            formatted_diff = ""
            for line in diff_text.splitlines():
                if line.startswith('+'): formatted_diff += f"[green]{line}[/green]\n"
                elif line.startswith('-'): formatted_diff += f"[red]{line}[/red]\n"
                else: formatted_diff += f"{line}\n"
            console.print(Panel(formatted_diff, title="Diff Preview"))
        else:
            console.print("[dim]No changes detected.[/dim]")

        console.print("[bold yellow]Options: (y)es, (n)o, (r)eason[/bold yellow]")
        clear_input_buffer()
        choice = Prompt.ask("[red]Apply this patch?[/red]", choices=["y", "n", "r"], default="n")
        
        if choice == "n": return "ACTION_DENIED_BY_USER"
        elif choice == "r":
            reason = Prompt.ask("[yellow]Enter reason for denial[/yellow]")
            return f"FEEDBACK by the user: {reason}"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        
        return f"Success! Replaced code at line {start_idx + 1}"

    except Exception as e:
        console.print(f"[red]Error applying patch:[/red] {str(e)}")
        return f"Error: {str(e)}"
