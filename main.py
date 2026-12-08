
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

# 1. Load API key
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found!")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"


# 2. Sample order database
orders = {
    "A123": {"status": "Shipped", "delivery": "December 10"},
    "A124": {"status": "Processing", "delivery": "December 12"},
    "A125": {"status": "Delivered", "delivery": "December 7"},
    "A126": {"status": "Out for delivery", "delivery": "December 8"},
    "A127": {"status": "Cancelled", "delivery": "Not applicable"},
    "A128": {"status": "Shipped", "delivery": "December 11"}
}


# 3. Python tool function
def lookup_order_status(order_id: str) -> dict:
    """Look up the current shipping status of an order by its ID."""

    order_id = order_id.strip().upper()

    if order_id in orders:
        return {
            "order_id": order_id,
            "found": True,
            **orders[order_id]
        }

    return {
        "order_id": order_id,
        "found": False,
        "message": "Order not found"
    }


# 4. Define tool schema
order_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="lookup_order_status",
            description="Look up an order's shipping status using its ID.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "order_id": types.Schema(
                        type=types.Type.STRING,
                        description="The customer's order ID"
                    )
                },
                required=["order_id"]
            )
        )
    ]
)


# 5. Configure tool calling
config = types.GenerateContentConfig(
    tools=[order_tool],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(
        disable=True
    )
)


# 6. Retry helper
def generate_with_retry(contents, config):
    for attempt in range(3):
        try:
            print(f"Gemini request attempt {attempt + 1}...")

            return client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=config
            )

        except errors.ServerError:
            if attempt == 2:
                raise

            wait = 5 * (attempt + 1)

            print(f"Server busy. Retrying in {wait} seconds...")
            time.sleep(wait)


# 7. Get user question
question = input("\nAsk about your order: ")

print("\nUser:", question)


# 8. First Gemini request
print("\nSending request to Gemini...")

response = generate_with_retry(question, config)


# 9. Inspect function call
print("\n========== TOOL CALL ==========")

function_response = None
function_name = None
function_arguments = None

for candidate in response.candidates or []:
    for part in candidate.content.parts or []:

        if part.function_call:
            function_name = part.function_call.name
            function_arguments = part.function_call.args

            print("Function:", function_name)
            print("Arguments:", function_arguments)

            if function_name == "lookup_order_status":
                function_response = lookup_order_status(
                    function_arguments["order_id"]
                )

                print("\nPython function executed!")
                print("Tool result:", function_response)


# 10. Handle missing function calls
if function_response is None:
    print("\nAI Response:")
    print(response.text or "No response received.")
    raise SystemExit


# 11. Send function result back to Gemini
print("\nSending tool result back to Gemini...")

tool_result = types.Part.from_function_response(
    name=function_name,
    response=function_response
)

conversation = [
    types.Content(
        role="user",
        parts=[types.Part.from_text(text=question)]
    ),
    response.candidates[0].content,
    types.Content(
        role="user",
        parts=[tool_result]
    )
]

# 12. Generate final answer with retries
final_response = generate_with_retry(
    conversation,
    types.GenerateContentConfig()
)


# 13. Display final answer
print("\n========== FINAL AI ANSWER ==========")

print(final_response.text or "No text response received.")

print("\n========== PROJECT COMPLETED ==========")
