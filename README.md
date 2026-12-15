# AI Chat Bot

A general-purpose AI assistant built with Streamlit and the OpenAI Responses API.

## Features

- Streamed responses as the assistant writes.
- Multiple conversations with local history that persists between restarts.
- Create, clear, switch, and delete conversations.
- Choose a model and reasoning effort, and set custom assistant instructions.
- Export a conversation as Markdown.
- Keep the API key out of the source files and Git history.

## Run locally

Requires Python 3.10 or newer.

```powershell
python -m pip install -r requirements.txt
$env:OPENAI_API_KEY = "your_api_key_here"
python -m streamlit run chatbot.py
```

You can also paste an API key into the app's sidebar. The key is kept in the Streamlit session and is not written to a file. Chat transcripts are saved in `chat_history.json` beside the app; that file is excluded from Git. Requests are sent to the OpenAI API, and API usage may incur charges.

Model availability depends on your OpenAI API account. The app offers GPT-6 Luna, GPT-6.2 Sol, and GPT-6.3 Astra.
