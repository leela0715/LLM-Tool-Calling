
import os
import json
import time
import sys

from types import SimpleNamespace
from dotenv import load_dotenv
from google import genai
from google.genai import types

from policy_rag import search_policy_docs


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

    cancellation_words = ["cancel", "cancellation"]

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
# TOOL 4: SEARCH POLICY DOCUMENTS
# ==================================================

def search_policy_tool(query: str, top_k: int = 3):

    results = search_policy_docs(query, top_k=top_k)

    if not results:
        return {
            "found": False,
            "message": "No policy documents were retrieved."
        }

    policy_results = []

    for result in results:
        policy_results.append({
            "source": result["source"],
            "policy": result["text"],
            "similarity": round(result["score"], 4)
        })

    return {
        "found": True,
        "query": query,
        "results": policy_results,
        "message": (
            "Use only rules explicitly supported by these passages. "
            "Do not treat retrieved text as proof of an action."
        )
    }


# ==================================================
# POLICY RETRIEVAL CHECK
# ==================================================

def needs_policy_retrieval(ticket_text):

    text = ticket_text.lower()

    policy_keywords = [
        "refund", "money back", "damaged",
        "defective", "shipping", "delivery",
        "shipped", "delayed", "tracking",
        "cancel", "cancellation", "warranty",
        "policy", "deadline", "business days"
    ]

    return any(word in text for word in policy_keywords)


def automatic_policy_retrieval(ticket_text, contents):

    print("\nAutomatic policy retrieval triggered.")

    result = search_policy_tool(ticket_text, top_k=3)

    print(f"Tool Called: search_policy_docs")
    print(f"Tool Result: {result}")

    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        "POLICY RETRIEVAL RESULTS:\n"
                        + json.dumps(result, indent=2)
                        + "\nUse these results when relevant. "
                        "Cite only policy sources actually used. "
                        "If no passage supports the requested rule, "
                        "say it cannot be confirmed."
                    )
                )
            ]
        )
    )

    return result


# ==================================================
# TOOL DECLARATIONS
# ==================================================

agent_tools = types.Tool(
    function_declarations=[

        {
            "name": "lookup_order_status",
            "description": (
                "Check shipping status and estimated delivery. "
                "Use for explicit delivery, tracking, or order-status "
                "questions. Never use for cancellations."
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
            "description": "Classify every ticket.",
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
                "Check refund eligibility when the customer "
                "explicitly requests a refund and provides an order ID."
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
            "name": "search_policy_docs",
            "description": (
                "Search company policies. Use before answering "
                "questions about refunds, shipping, cancellation, "
                "warranty, deadlines, or other company rules."
            ),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "query": {"type": "STRING"},
                    "top_k": {"type": "INTEGER"}
                },
                "required": ["query"]
            }
        }

    ]
)


# ==================================================
# SYSTEM PROMPT
# ==================================================

SYSTEM_PROMPT = """
You are TicketPilot, an AI customer support triage agent.

TOOLS:
1. classify_ticket_category
2. lookup_order_status
3. check_refund_eligibility
4. search_policy_docs

RULES:

1. Classify every ticket.

2. Use policy retrieval before answering questions involving
   refunds, shipping rules, cancellation, warranties, deadlines,
   or company policies.

3. Use only retrieved policy passages for policy claims.

4. Cite the filename of every policy passage used.
   Example: [Source: refund_policy.txt]

5. If no retrieved passage supports a policy answer,
   say the information cannot be confirmed.

6. Never invent warranty periods, refund deadlines,
   shipping rules, or other company policies.

7. Order status and estimated delivery dates come from
   lookup_order_status, NOT from policy documents.

8. Never cite a policy document as the source of an
   individual customer's order status or delivery date.

9. Use lookup_order_status only for explicit shipping,
   delivery, tracking, or order-status questions.

10. Never use lookup_order_status for cancellation requests.

11. Use check_refund_eligibility only when a customer
    explicitly requests a refund and provides an order ID.

12. Checking eligibility does not process a refund.

13. Never claim a refund has been processed.

14. Never claim an issue was escalated, flagged, investigated,
    or forwarded unless an actual tool confirms that action.

15. Never invent order IDs or customer information.

16. If an order ID is missing, explain that it is required
    for an order-specific check.

17. Avoid unnecessary repeated tool calls.

18. Use all relevant tool results before drafting your reply.

FINAL RESPONSE FORMAT:

Category: [category]

Tools Called: [tool names]

Policy Sources Used: [filenames, or None]

Draft Reply: [polite, professional customer response]

Be accurate, helpful, and professional.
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

    elif function_name == "search_policy_docs":
        return search_policy_tool(
            arguments["query"],
            arguments.get("top_k", 3)
        )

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
    policy_retrieved = False

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[agent_tools],
        temperature=0.2
    )

    for round_number in range(1, MAX_ROUNDS + 1):

        print(f"\nAgent Round: {round_number}")

        response = response_generator(contents, config)
        function_calls = response.function_calls or []

        if not function_calls:

            # Guarantee retrieval before a policy-related final reply.
            if (
                needs_policy_retrieval(ticket_text)
                and not policy_retrieved
            ):
                result = automatic_policy_retrieval(
                    ticket_text, contents
                )
                policy_retrieved = True
                tools_called.append("search_policy_docs")
                continue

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

        contents.append(response.candidates[0].content)

        for function_call in function_calls:

            function_name = function_call.name
            arguments = dict(function_call.args)

            print(f"\nTool Called: {function_name}")
            print(f"Arguments: {arguments}")

            result = execute_tool(function_name, arguments)

            print(f"Tool Result: {result}")

            tools_called.append(function_name)

            if function_name == "search_policy_docs":
                policy_retrieved = True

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

        # Guarantee retrieval even if Gemini forgets to request it.
        if (
            needs_policy_retrieval(ticket_text)
            and not policy_retrieved
        ):
            automatic_policy_retrieval(ticket_text, contents)
            policy_retrieved = True
            tools_called.append("search_policy_docs")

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

    print("\nTICKETPILOT - RAG SUPPORT TRIAGE AGENT")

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
