# TicketPilot – AI Support Ticket Triage Agent

TicketPilot is a Gemini-powered AI support triage agent that automatically analyzes customer support tickets, classifies issues, checks order and refund information, and drafts helpful customer replies using multiple tools.

## 🚀 Features

- **Automatic Ticket Classification:** Categorizes tickets into Billing, Shipping, Bug, or Other.
- **Order Status Lookup:** Retrieves order and delivery information using an AI-callable Python function.
- **Refund Eligibility Check:** Checks whether an order qualifies for a refund.
- **Multi-Tool Calling:** Allows the AI agent to call multiple tools to handle a single customer request.
- **Automated Reply Drafting:** Generates customer-friendly responses based on tool results.
- **Safety Cap:** Limits tool-calling rounds to prevent infinite loops.
- **Multiple Test Tickets:** Processes 10 sample customer support tickets from a JSON file.

## 🛠️ Technologies Used

- Python
- Google Gemini API
- Google GenAI SDK
- python-dotenv
- JSON

## 🧠 Available AI Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category()` | Classifies tickets into billing, shipping, bug, or other |
| `lookup_order_status()` | Checks order and delivery status |
| `check_refund_eligibility()` | Checks refund eligibility |

## 📂 Project Structure

```text
LLM-Tool-Calling/
│
├── main.py          # Main AI agent and tool-calling logic
├── tickets.json     # Sample customer support tickets
├── .env             # Gemini API key (not uploaded)
├── .gitignore       # Excludes sensitive and unnecessary files
└── README.md        # Project documentation
```

## ⚙️ Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/leela0715/LLM-Tool-Calling.git
cd LLM-Tool-Calling
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

Activate it:

**Mac/Linux**
```bash
source venv/bin/activate
```

**Windows**
```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install google-genai python-dotenv
```

### 4. Configure the API key

Create a `.env` file in the project folder:

```env
GEMINI_API_KEY=your_api_key_here
```

Replace the placeholder with your Gemini API key.

**Important:** Never upload your `.env` file or expose your API key on GitHub.

## ▶️ Run the Project

Run the agent to process all sample tickets:

```bash
python main.py
```

## 🧪 Safety Cap Test

To verify that the agent prevents infinite tool-calling loops:

```bash
python main.py --test-safety-cap
```

The test simulates repeated tool calls and verifies that the agent stops after the configured maximum of five rounds.

## 📌 Example Workflow

1. A customer submits a support ticket.
2. The AI agent analyzes the ticket.
3. It classifies the issue using the classification tool.
4. It selects additional tools when necessary, such as order lookup or refund eligibility.
5. It uses the tool results to draft a customer-friendly response.
6. The safety cap prevents excessive tool-calling rounds.

## 🎯 Learning Outcomes

- Understanding Gemini function calling.
- Building AI agents that use multiple Python tools.
- Implementing multi-turn tool-calling workflows.
- Handling tool responses and API errors.
- Adding safety limits to AI agent execution.

## 👩‍💻 Author

**Leela Laalini Vangapaty**

GitHub: https://github.com/leela0715

---

Built as part of the **SkillMe AI Engineer Internship – Week 2 Project**.