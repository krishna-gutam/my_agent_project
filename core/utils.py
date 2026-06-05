import sys
import json
from config import GLOBAL_REGISTRY_PATH, console

def build_skills_index() -> str:
    """Dynamically reads manifest files to construct a low-token summary index."""
    if not GLOBAL_REGISTRY_PATH.exists():
        return "No skills registry found."
        
    summaries = []
    for skill_dir in GLOBAL_REGISTRY_PATH.iterdir():
        if skill_dir.is_dir():
            manifest_file = skill_dir / "manifest.json"
            if manifest_file.exists():
                try:
                    with open(manifest_file, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                        skill_id = meta.get('id', skill_dir.name)
                        summary = meta.get('summary', 'No summary provided.')
                        summaries.append(f"- **{skill_id}**: {summary}")
                except json.JSONDecodeError:
                    console.print(f"[dim red]Warning: Invalid JSON in {manifest_file}[/dim red]")
                    
    return "\n".join(summaries) if summaries else "No specialized skills loaded."

def clear_input_buffer():
    try:
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getch()
    except ImportError:
        import termios
        try:
            termios.tcflush(sys.stdin, termios.TCIOFLUSH)
        except Exception:
            pass

def sanitize_content(content) -> str:
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        extracted = []
        for block in content:
            if isinstance(block, str):
                extracted.append(block)
            elif isinstance(block, dict) and "text" in block:
                extracted.append(block["text"])
        return "\n".join(extracted)
    return str(content)

def get_token_count(llm, messages: list) -> int:
    try:
        return llm.get_num_tokens_from_messages(messages)
    except Exception:
        return 0
