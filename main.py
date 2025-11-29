import sys
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from functions.get_files_info import schema_get_files_info
from functions.get_file_content import schema_get_file_content
from functions.run_python_file import schema_run_python_file
from functions.write_file import schema_write_file
from call_function import call_function, available_functions

MAX_STEPS = 20

system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan.
You always use your tools when relevant and prioritize tool use for information gathering. 
You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file,
    ]
)

def main():
    load_dotenv()

    verbose = "--verbose" in sys.argv
    args = []
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            args.append(arg)

    if not args:
        print("AI Code Assistant")
        print('\nUsage: python main.py "your prompt here" [--verbose]')
        print('Example: python main.py "How do I build a calculator app?"')
        sys.exit(1)

    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    user_prompt = " ".join(args)

    if verbose:
        print(f"User prompt: {user_prompt}\n")

    messages = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]

    for step in range(MAX_STEPS):
        try:
            result = generate_content(client, messages, verbose=verbose)
            finished = result["finished"]
            final_text = result["final_text"]

            if finished:
                print("\n=== FINAL RESPONSE ===")
                print(final_text)
                break

        except Exception as e:
            print(f"Error during step {step}: {e}")
            break
    else:
        print("Reached maximum steps (20) without finishing.")

def generate_content(client, messages, verbose):
    response = client.models.generate_content(
        model="gemini-2.0-flash-001",
        contents=messages,
        config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),
    )
    if verbose:
        print("Prompt tokens:", response.usage_metadata.prompt_token_count)
        print("Response tokens:", response.usage_metadata.candidates_token_count)

    for x in response.candidates:
        messages.append(x.content)

    function_calls = response.function_calls

    if function_calls is None:
        finished = True
        final_text = response.text
        print("Response:")
        print(response.text)
        return {
            "finished": finished,
            "final_text": final_text
        }

    for call in function_calls:
        name = call.name
        args = call.args
        print(f"Calling function: {call.name}({call.args})")

        function_responses = []
    for function_call_part in response.function_calls:
        function_call_result = call_function(function_call_part, verbose)
        if (
            not function_call_result.parts
            or not function_call_result.parts[0].function_response
        ):
            raise Exception("empty function call result")
        if verbose:
            print(f"-> {function_call_result.parts[0].function_response.response["result"]}")
        function_responses.append(function_call_result.parts[0])

    if not function_responses:
        raise Exception("no function responses generated, exiting.")

    messages.append(
        types.Content(
            role="user",
            parts=function_responses
        )
    )

    return {
            "finished": False,
            "final_text": None
    }

if __name__ == "__main__":
    main()
