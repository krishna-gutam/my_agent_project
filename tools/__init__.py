from .file_ops import list_files, read_files, write_file, fetch_code, apply_patch
from .system_ops import run_command, load_skill

base_tools = [
    list_files, read_files, write_file, fetch_code, apply_patch, 
    run_command, load_skill
]
