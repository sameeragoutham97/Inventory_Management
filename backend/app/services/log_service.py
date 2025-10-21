import os
import subprocess
from typing import List
from pathlib import Path


def get_container_logs(container_name: str = "backend", lines: int = 100) -> List[str]:
    """
    Get logs from log files (since Docker isn't available inside container).

    Args:
        container_name: Name of the log source (backend, frontend, sqlite-browser)
        lines: Number of lines to retrieve (default: 100)

    Returns:
        List of log lines
    """
    # Map container names to log file paths
    log_dir = Path("/app/logs")
    log_files = {
        "backend": log_dir / "backend.log",
        "frontend": log_dir / "frontend.log",
        "sqlite-browser": log_dir / "sqlite-browser.log"
    }

    log_file = log_files.get(container_name)

    if not log_file:
        return [f"Unknown log source: {container_name}. Available: backend, frontend, sqlite-browser"]

    if not log_file.exists():
        return [f"Log file not found: {log_file}. Container may not have written logs yet."]

    try:
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.readlines()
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
    sources = {
        "docker_containers": ["backend", "frontend", "sqlite-browser"],
        "log_files": []
    }

    # Check for log files in logs directory
    logs_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
    if os.path.exists(logs_dir):
        sources["log_files"] = [
            f for f in os.listdir(logs_dir)
            if f.endswith('.log') or f.endswith('.txt')
        ]

    return sources