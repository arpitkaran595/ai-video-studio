"""
cli.py — Main CLI Entrypoint for AI Video Studio

Usage:
    .\\.venv\\Scripts\\python.exe cli.py doctor
    .\\.venv\\Scripts\\python.exe cli.py create-job --job-id my_job -i input.mp4
    .\\.venv\\Scripts\\python.exe cli.py analyze --job-dir jobs/my_job
    .\\.venv\\Scripts\\python.exe cli.py show-review --job-dir jobs/my_job
    .\\.venv\\Scripts\\python.exe cli.py approve --job-dir jobs/my_job --version 1
    .\\.venv\\Scripts\\python.exe cli.py export --job-dir jobs/my_job --target ffmpeg
"""

import sys
from core.cli import cli

if __name__ == "__main__":
    cli()
