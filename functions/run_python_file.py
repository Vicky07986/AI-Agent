import os
import subprocess
from google.genai import types

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)


def run_python_file(working_directory, file_path, args=[]):
    try:
        base_dir = os.path.abspath(".")
        abs_working_dir = os.path.abspath(os.path.join(base_dir, working_directory))
        abs_file_path = os.path.abspath(os.path.join(base_dir, working_directory, file_path))

        if not abs_file_path.startswith(abs_working_dir):
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.isfile(abs_file_path):
            return f'Error: File "{file_path}" not found.'
        if not abs_file_path.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file.'

        command = ["python", abs_file_path] + args
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=abs_working_dir,
            timeout=30
        )

        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()

        output_parts = []

        if stdout:
            output_parts.append("STDOUT:\n" + stdout)
        if stderr:
            output_parts.append("STDERR:\n" + stderr)
        if completed.returncode != 0:
            output_parts.append(f"Process exited with code {completed.returncode}")

        if not output_parts:
            return "No output produced."

        return "\n".join(output_parts)
    except Exception as e:
       return f"Error: executing Python file: {e}"

