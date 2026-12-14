
import os
import json
import time
import sys

from types import SimpleNamespace
from dotenv import load_dotenv
from google import genai
from google.genai import types


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file.")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"

MAX_ROUNDS = 5
REQUEST_INTERVAL = 5
MAX_RETRIES = 4

last_request_time = 0


# ==================================================
# FAKE ORDER DATABASE
# ==================================================

orders = {
    "A123": {"status": "Shipped", "delivery": "December 10"},
    "B456": {"status": "Delivered", "delivery": "December 5"},
    "C789": {"status": "Processing", "delivery": "December 18"},
    "D234": {"status": "Delayed", "delivery": "December 20"},
    "E567": {"status": "Delivered", "delivery": "December 8"},
    "F890": {"status": "Delivered", "delivery": "December 12"},
    "G123": {"status": "Processing", "delivery": "December 22"}
}

refund_orders = {
    "A123": False,
    "B456": True,
    "C789": False,
    "D234": True,
    "E567": False,
    "F890": True,
    "G123": False
}


# ==================================================
# TOOL 1: LOOKUP ORDER STATUS
# ==================================================

def lookup_order_status(order_id: str):

    if order_id in orders:
        return {
            "found": True,
            "order_id": order_id,
            "status": orders[order_id]["status"],
            "delivery": orders[order_id]["delivery"]
        }

    return {
        "found": False,
        "order_id": order_id,
        "message": "Order not found."
    }


# ==================================================
# TOOL 2: CLASSIFY TICKET
# ==================================================

def classify_ticket_category(text: str):

    text = text.lower()

    billing_words = [
        "refund", "payment", "charged",
        "billing", "invoice", "duplicate charge",
        "money back", "overcharged"
    ]

    cancellation_words = [
        "cancel", "cancellation"
    ]

    shipping_words = [
        "delivery", "delivered", "shipping",
        "shipped", "package", "parcel",
        "tracking", "not arrived", "not received",
        "where is my order", "delayed"
    ]

    bug_words = [
        "bug", "crash", "crashing",
        "error", "not working", "broken",
        "website issue", "app issue"
    ]

    # Cancellation is not a shipping-status request
    if any(word in text for word in cancellation_words):
        return {"category": "other"}

    if any(word in text for word in billing_words):
        return {"category": "billing"}

    if any(word in text for word in shipping_words):
        return {"category": "shipping"}

    if any(word in text for word in bug_words):
        return {"category": "bug"}

    return {"category": "other"}


# ==================================================
# TOOL 3: CHECK REFUND ELIGIBILITY
# ==================================================

def check_refund_eligibility(order_id: str):

    if order_id not in refund_orders:
        return {
            "found": False,
            "order_id": order_id,
            "message": "Order not found."
        }

    return {
        "found": True,
        "order_id": order_id,
        "eligible": refund_orders[order_id]
    }


# ==================================================
# TOOL DECLARATIONS
# ==================================================

agent_tools = types.Tool(
    function_declarations=[

        {
            "name": "lookup_order_status",
            "description": (
                "Check shipping status and estimated delivery. "
                "Use only when the customer asks about delivery, "
                "tracking, or order status."
            ),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "order_id": {"type": "STRING"}
                },
                "required": ["order_id"]
            }
        },

        {
            "name": "classify_ticket_category",
            "description": (
                "Classify every ticket as billing, shipping, "
                "bug, or other."
            ),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "text": {"type": "STRING"}
                },
                "required": ["text"]
            }
        },

        {
            "name": "check_refund_eligibility",
            "description": (
                "Check refund eligibility only when the customer "
                "explicitly requests a refund and provides an order ID."
            ),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "order_id": {"type": "STRING"}
                },
                "required": ["order_id"]
            }
        }

    ]
)


# ==================================================
# SYSTEM PROMPT
# ==================================================

SYSTEM_PROMPT = """
You are TicketPilot, a customer support triage agent.

Rules:

1. Classify every ticket using classify_ticket_category.
2. Use lookup_order_status only for explicit shipping,
   delivery, tracking, or order-status questions.
3. Do not use order lookup for billing-only issues.
4. Use check_refund_eligibility only for explicit refund
   or money-back requests with an order ID.
5. Never invent order IDs or customer information.
6. If an order ID is missing, explain that it is required.
7. Checking refund eligibility does not process a refund.
8. Never claim that a refund has been processed.
9. Never claim that a team has been notified or an issue escalated.
10. Avoid unnecessary repeated tool calls.

After using the required tools, provide:

Category: [category]
Tools Called: [tool names]
Draft Reply: [polite customer response]

Be clear, helpful, and professional.
"""


# ==================================================
# TOOL EXECUTION
# ==================================================

def execute_tool(function_name, arguments):

    if function_name == "lookup_order_status":
        return lookup_order_status(arguments["order_id"])

    elif function_name == "classify_ticket_category":
        return classify_ticket_category(arguments["text"])

    elif function_name == "check_refund_eligibility":
        return check_refund_eligibility(arguments["order_id"])

    return {"error": "Unknown tool."}


# ==================================================
# API REQUEST WITH RETRIES
# ==================================================

def generate_response(contents, config):

    global last_request_time

    for attempt in range(MAX_RETRIES):

        elapsed = time.time() - last_request_time
        wait_time = REQUEST_INTERVAL - elapsed

        if wait_time > 0:
            time.sleep(wait_time)

        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=config
            )

            last_request_time = time.time()
            return response

        except Exception as error:

            last_request_time = time.time()
            message = str(error)

            if "429" in message:
                wait_time = 60
                print(f"Rate limit reached. Retrying in {wait_time}s...")
                time.sleep(wait_time)

            elif "503" in message or "UNAVAILABLE" in message:
                wait_time = 10 * (attempt + 1)
                print(f"Gemini unavailable. Retrying in {wait_time}s...")
                time.sleep(wait_time)

            else:
                raise

    raise RuntimeError("Gemini API unavailable after retries.")


# ==================================================
# AGENT LOOP
# ==================================================

def run_agent(ticket, response_generator=generate_response):

    ticket_id = ticket.get("id", "Unknown")
    subject = ticket.get("subject", "")
    body = ticket.get("body", "")
    email = ticket.get("customer_email", "Not provided")
    order_id = ticket.get("order_id")

    ticket_text = (
        f"Subject: {subject}\n"
        f"Message: {body}\n"
        f"Customer Email: {email}\n"
        f"Order ID: {order_id or 'Not provided'}"
    )

    print("\n" + "=" * 60)
    print(f"TICKET ID: {ticket_id}")
    print(f"SUBJECT: {subject}")
    print(f"BODY: {body}")
    print("=" * 60)

    contents = [ticket_text]
    tools_called = []

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[agent_tools],
        temperature=0.2
    )

    for round_number in range(1, MAX_ROUNDS + 1):

        print(f"\nAgent Round: {round_number}")

        response = response_generator(contents, config)
        function_calls = response.function_calls

        # No more tool calls: return final response
        if not function_calls:

            print("\nFINAL RESPONSE")
            print("-" * 50)

            if response.text:
                print(response.text)
            else:
                print("No final response generated.")

            print("\nTOOLS CALLED:")

            for name in tools_called:
                print(f"- {name}")

            return True

        # Save model function-call message
        contents.append(response.candidates[0].content)

        # Execute all requested tools
        for function_call in function_calls:

            function_name = function_call.name
            arguments = dict(function_call.args)

            print(f"\nTool Called: {function_name}")
            print(f"Arguments: {arguments}")

            result = execute_tool(function_name, arguments)

            print(f"Tool Result: {result}")

            tools_called.append(function_name)

            # Gemini function response must use role="user"
            contents.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_function_response(
                            name=function_name,
                            response=result
                        )
                    ]
                )
            )

    # Safety cap reached
    print("\nWARNING: Maximum tool-call rounds reached.")
    print("Agent stopped to prevent an infinite loop.")

    print("\nTOOLS CALLED:")

    for name in tools_called:
        print(f"- {name}")

    return False


# ==================================================
# SAFETY CAP TEST
# ==================================================

def test_safety_cap():

    print("\nSAFETY CAP TEST")
    print("Simulating repeated tool calls...")

    confusing_ticket = {
        "id": "TEST-99",
        "subject": "Conflicting order and refund request",
        "body": (
            "I need help with my order status and refund. "
            "The order information is confusing."
        ),
        "customer_email": "test@example.com",
        "order_id": "UNKNOWN999"
    }

    # Simulate a model that keeps requesting a tool.
    # This deliberately tests the loop limit without API calls.
    def fake_response_generator(contents, config):

        fake_content = types.Content(
            role="model",
            parts=[types.Part.from_text(text="Safety test tool call")]
        )

        fake_call = SimpleNamespace(
            name="classify_ticket_category",
            args={"text": "Confusing test ticket"}
        )

        return SimpleNamespace(
            function_calls=[fake_call],
            candidates=[
                SimpleNamespace(content=fake_content)
            ],
            text=None
        )

    result = run_agent(
        confusing_ticket,
        response_generator=fake_response_generator
    )

    if result is False:
        print("\nSUCCESS: Safety cap verified!")
        print(f"Agent stopped after {MAX_ROUNDS} rounds.")
    else:
        print("\nSafety cap test did not behave as expected.")


# ==================================================
# MAIN PROGRAM
# ==================================================

def main():

    print("\nTICKETPILOT - SUPPORT TRIAGE AGENT")

    try:
        with open("tickets.json", "r", encoding="utf-8") as file:
            tickets = json.load(file)

    except FileNotFoundError:
        print("Error: tickets.json not found.")
        return

    except json.JSONDecodeError:
        print("Error: Invalid JSON in tickets.json.")
        return

    print(f"Total Tickets: {len(tickets)}")

    for ticket in tickets:

        try:
            run_agent(ticket)

        except Exception as error:
            print(f"\nTicket failed: {error}")

        time.sleep(2)

    print("\n" + "=" * 60)
    print("ALL TICKETS PROCESSED")
    print("=" * 60)


# ==================================================
# PROGRAM ENTRY POINT
# ==================================================

if __name__ == "__main__":

    if "--test-safety-cap" in sys.argv:
        test_safety_cap()
    else:
        main()
