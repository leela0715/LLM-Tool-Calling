# LLM Tool Calling – Order Status Assistant

A Python-based AI assistant that uses Google's Gemini API to identify and execute Python functions through LLM tool calling.

## Overview

This project demonstrates how Large Language Models can interact with Python functions to retrieve information and generate natural-language responses.

Users can ask about an order, and Gemini determines when to call the `lookup_order_status()` function to retrieve the corresponding order details.

## Features

- Google Gemini API integration
- LLM-powered function and tool calling
- Python-based order lookup system
- Valid and invalid order ID handling
- Natural-language AI responses
- Secure API key management using environment variables

## Technologies Used

- Python
- Google Gemini API
- Google GenAI SDK
- python-dotenv

## How It Works

1. User enters an order-related query.
2. Gemini analyzes the request.
3. Gemini selects the appropriate Python function.
4. `lookup_order_status()` retrieves the order details.
5. The function result is sent back to Gemini.
6. Gemini generates a response for the user.

## Sample Test Cases

| Order ID | Result |
|---|---|
| A123 | Shipped |
| A124 | Processing |
| A125 | Delivered |
| XYZ999 | Order not found |

## Installation and Setup

**1. Clone the repository**

```bash
git clone https://github.com/leela0715/LLM-Tool-Calling.git
cd LLM-Tool-Calling
```

**2. Create and activate a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure your API key**

Create a `.env` file and add:

```env
GEMINI_API_KEY=your_api_key_here
```

Get your API key from [Google AI Studio](https://aistudio.google.com/).

**5. Run the application**

```bash
python main.py
```

## Key Learnings

- LLM function and tool calling
- Gemini API integration
- Python function execution
- Tool response handling
- Environment variable management

## Author

Developed as part of my hands-on learning in Generative AI and LLM application development.
