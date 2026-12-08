# 🤖 LLM Tool Calling – Order Status Assistant

<p align="center">
  <b>An AI-powered Order Status Assistant using Python and Google Gemini API</b>
</p>

## 📌 Overview

The **LLM Tool Calling – Order Status Assistant** is a Python-based AI application that demonstrates how Large Language Models (LLMs) can interact with external tools to perform real tasks.

Built using Google's Gemini API, the assistant understands user queries, identifies when a Python function needs to be executed, retrieves order information, and generates human-friendly responses.

Instead of simply generating text, the AI can call Python functions and use their results to answer questions accurately.

## ✨ Features

- 🤖 Google Gemini API integration
- 🔧 LLM-powered function and tool calling
- 📦 Python-based order lookup system
- 🔍 Supports valid and invalid order IDs
- 💬 Natural-language AI-generated responses
- 🔄 API retry handling for temporary errors
- 🔐 Secure API key management using environment variables

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application development |
| Google Gemini API | AI-powered responses and tool selection |
| Google GenAI SDK | Gemini API integration |
| python-dotenv | Environment variable management |

## 🏗️ System Architecture

The application follows a tool-calling workflow:

```text
              User
                |
                v
       Python Application
                |
                v
           Gemini API
                |
          Tool Selection
                |
                v
      lookup_order_status()
                |
                v
         Order Database
                |
           Tool Result
                |
                v
           Gemini API
                |
                v
      Natural Language Response
```

## ⚙️ How It Works

1. The user enters an order-related question.
2. The question is sent to the Gemini API.
3. Gemini identifies the appropriate Python tool.
4. The Python function `lookup_order_status()` executes.
5. The function searches the order database.
6. The tool result is sent back to Gemini.
7. Gemini generates a natural-language response for the user.

## 💬 Sample Interactions

### Example 1: Valid Order

**User Input:**
```text
What's the status of order A123?
```

**AI Response:**
```text
Order A123 has been shipped and is scheduled
to be delivered on December 10.
```

### Example 2: Invalid Order

**User Input:**
```text
What's the status of order XYZ999?
```

**AI Response:**
```text
I'm sorry, but I couldn't find an order with
the ID "XYZ999". Could you please double-check
the order number and try again?
```

## 🧪 Test Cases

| Order ID | Expected Result |
|---|---|
| A123 | Shipped – December 10 |
| A124 | Processing – December 12 |
| A125 | Delivered – December 7 |
| A126 | Out for delivery – December 8 |
| A127 | Cancelled |
| A128 | Shipped – December 11 |
| XYZ999 | Order not found |

## 📂 Project Structure

```text
LLM-Tool-Calling/
│
├── main.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## 🚀 Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Navigate to the Project Folder

```bash
cd LLM-Tool-Calling
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure the Gemini API Key

Create a `.env` file in the project directory and add:

```env
GEMINI_API_KEY=your_api_key_here
```

Get your API key from [Google AI Studio](https://aistudio.google.com/).

### 7. Run the Application

```bash
python main.py
```

## 🧠 Key Concepts Demonstrated

- Large Language Models (LLMs)
- Function Calling and Tool Selection
- Python Function Execution
- Tool Response Handling
- API Integration
- Environment Variable Management
- Error Handling and Retry Mechanisms

## 📚 Key Learnings

Through this project, I gained practical experience in:

- Integrating an LLM with a Python application.
- Understanding how AI models select and invoke external tools.
- Executing Python functions based on AI-generated function calls.
- Passing tool execution results back to an LLM.
- Building an end-to-end AI-powered application.

## 🔮 Future Enhancements

- Integrate a real order management database.
- Build an interactive Streamlit chat interface.
- Add order cancellation and modification features.
- Integrate real-time delivery tracking APIs.
- Support multiple tools such as product information and customer support.

## 🔐 Security

- API keys are stored using environment variables.
- The `.env` file is excluded from Git using `.gitignore`.
- Sensitive credentials should never be committed to the repository.

## 👩‍💻 Author

Developed as a hands-on project to explore **LLM Tool Calling, Python Function Integration, and Generative AI Applications**.

---

<p align="center">
  ⭐ If you find this project interesting, consider giving it a star!
</p>