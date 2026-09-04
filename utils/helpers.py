import os
import re

def format_file_size(size_in_bytes: int) -> str:
    """Formats bytes into a human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_in_bytes < 1024.0:
            return f"{size_in_bytes:.2f} {unit}"
        size_in_bytes /= 1024.0
    return f"{size_in_bytes:.2f} PB"

def get_file_extension(filename: str) -> str:
    """Returns the lowercased file extension including the dot."""
    return os.path.splitext(filename)[1].lower()

def sanitize_filename(filename: str) -> str:
    """Removes potentially dangerous characters from a filename."""
    # Keep alphanumeric, dot, underscore, dash
    filename = os.path.basename(filename)
    return re.sub(r'[^a-zA-Z0-9.\-_]', '_', filename)

def truncate_text(text: str, max_length: int = 150) -> str:
    """Truncates text and adds ellipsis if it exceeds max_length."""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
