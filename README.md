# TicketPilot – RAG-Powered Support Triage Agent

TicketPilot is an AI-powered customer support triage agent built using Google's Gemini API. It classifies support tickets, retrieves order and refund information, and uses Retrieval-Augmented Generation (RAG) to generate policy-grounded responses.

## 🚀 Project Evolution

- **Week 1:** Built a Gemini tool-calling assistant for order status lookup.
- **Week 2:** Extended it into a multi-tool support ticket triage agent.
- **Week 3:** Integrated RAG to retrieve company policy documents and generate more accurate, traceable support responses.

## ✨ Features

- Automatic support ticket classification.
- Order status lookup using mock order data.
- Refund eligibility verification.
- Policy retrieval using semantic search.
- Text chunking with overlapping chunks.
- Gemini embedding generation.
- SHA-256-based embedding cache.
- Cosine similarity ranking.
- Policy source attribution in responses.
- Automatic policy retrieval for policy-related queries.
- Safety cap to prevent infinite tool-calling loops.
- Honest responses when policy information is unavailable.

## 🧠 RAG Implementation

The agent retrieves relevant information from four policy documents:

1. `refund_policy.txt`
2. `shipping_policy.txt`
3. `cancellation_policy.txt`
4. `escalation_policy.txt`

The RAG pipeline:

1. Loads policy documents.
2. Splits text into overlapping chunks.
3. Generates embeddings using Gemini.
4. Stores embeddings in a JSON cache.
5. Converts customer queries into embeddings.
6. Calculates cosine similarity.
7. Retrieves the top 3 relevant policy chunks.
8. Uses retrieved information to ground customer responses.

## 🛠️ Technologies Used

- Python
- Google Gemini API
- Gemini Embeddings
- Retrieval-Augmented Generation (RAG)
- Semantic Search
- JSON
- python-dotenv

## 📁 Project Structure

```text
LLM-Tool-Calling/
│
├── main.py
├── policy_rag.py
├── tickets.json
├── embeddings_cache.json
├── policy_docs/
│   ├── refund_policy.txt
│   ├── shipping_policy.txt
│   ├── cancellation_policy.txt
│   └── escalation_policy.txt
│
├── .env
├── .gitignore
└── README.md
```

## ⚙️ Setup and Installation

1. Clone the repository:

```bash
git clone https://github.com/leela0715/LLM-Tool-Calling.git
cd LLM-Tool-Calling
```

2. Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install google-genai python-dotenv
```

4. Create a `.env` file:

```env
GEMINI_API_KEY=your_api_key_here
```

5. Run the agent:

```bash
python main.py
```

6. Run the safety cap test:

```bash
python main.py --test-safety-cap
```

## 🧪 Testing

The project was tested using 10 sample customer support tickets.

- Refund-related tickets retrieved refund policy passages.
- Shipping-related tickets used order lookup and relevant policy information.
- Cancellation-related tickets retrieved cancellation rules.
- Unsupported policy questions received honest responses instead of invented rules.
- Repeated runs reused cached embeddings instead of generating them again.
- Safety cap test successfully stopped the agent after 5 tool-call rounds.

## 🔐 Environment Variables

Store your Gemini API key in `.env`. Never commit API keys or other secrets to GitHub.

## 🎯 Learning Outcomes

- Building AI agents with function calling.
- Integrating RAG into an existing tool-calling workflow.
- Creating semantic search pipelines.
- Working with vector embeddings and cosine similarity.
- Implementing caching for efficient embedding reuse.
- Improving reliability and traceability in AI-generated responses.

---

**Built as part of the SkillMe AI Engineer Internship.**