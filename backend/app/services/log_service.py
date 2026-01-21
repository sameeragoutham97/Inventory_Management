import os
import subprocess
from typing import List
from pathlib import Path
from ..core.config import settings


def get_container_logs(container_name: str = "backend", lines: int = 100) -> List[str]:
    """
    Get logs from log files.

    Args:
        container_name: Name of the log source (backend, frontend, sqlite-browser)
        lines: Number of lines to retrieve (default: 100)

    Returns:
        List of log lines
    """
    # Use configured log directory
    log_dir = Path(settings.LOG_DIR)

    # Map container names to log file paths
    log_files = {
        "backend": log_dir / "backend.log",
        "frontend": log_dir / "frontend.log",
        "sqlite-browser": log_dir / "sqlite-browser.log",
        "app": log_dir / "backend.log",  # Alias for backend
    }

    log_file = log_files.get(container_name)

    if not log_file:
        return [f"Unknown log source: {container_name}. Available: {', '.join(log_files.keys())}"]

    if not log_file.exists():
        # Create empty log file if it doesn't exist
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file.touch()
            return [f"Log file created: {log_file}. No logs yet - process some PDFs to generate logs."]
        except Exception as e:
            return [f"Log file not found and could not create: {log_file}. Error: {str(e)}"]

    try:
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.readlines()
            if not all_lines:
                return ["Log file is empty. Process some PDFs to generate logs."]
            return [line.rstrip('\n') for line in all_lines[-lines:]]
    except Exception as e:
        return [f"Error reading logs: {str(e)}"]


def get_log_file_content(log_file_path: str, lines: int = 100) -> List[str]:
    """
    Read last N lines from a log file.

    Args:
        log_file_path: Path to the log file
        lines: Number of lines to retrieve (default: 100)

    Returns:
        List of log lines
    """
    try:
        if not os.path.exists(log_file_path):
            return [f"Log file not found: {log_file_path}"]

        with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.readlines()
            return [line.rstrip('\n') for line in all_lines[-lines:]]
    except Exception as e:
        return [f"Error reading log file: {str(e)}"]


def get_available_logs() -> dict:
    """
    Get information about available log sources.

    Returns:
        Dictionary with available log sources
    """
    log_dir = Path(settings.LOG_DIR)

    sources = {
        "available_sources": ["backend", "frontend", "sqlite-browser", "app"],
        "log_files": [],
        "log_directory": str(log_dir)
    }

    # Check for log files in logs directory
    if log_dir.exists():
        sources["log_files"] = [
            f.name for f in log_dir.iterdir()
            if f.is_file() and (f.suffix == '.log' or f.suffix == '.txt')
        ]

    return sources


def clear_logs(source: str = "backend") -> dict:
    """
    Clear logs for a specific source.

    Args:
        source: Log source to clear

    Returns:
        Status dict
    """
    log_dir = Path(settings.LOG_DIR)
    log_file = log_dir / f"{source}.log"

    if not log_file.exists():
        return {"success": False, "message": f"Log file not found: {log_file}"}

    try:
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write("")
        return {"success": True, "message": f"Cleared logs for {source}"}
    except Exception as e:
        return {"success": False, "message": f"Error clearing logs: {str(e)}"}