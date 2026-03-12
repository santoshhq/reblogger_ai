# RebloggerAI

AI-powered technical blog generator using LangGraph and LLM orchestration.

## Features

- Generate structured technical blog posts from topics
- Uses LangGraph for workflow orchestration
- Supports multiple LLM providers (Groq, Google Gemini)
- Parallel section generation for faster output
- Markdown output with proper formatting

## Setup

1. Install dependencies:
```bash
uv sync
```

2. Create a `.env` file with your API keys:
```
GROQ_API_KEY=your_groq_key
GEMINI_API_KEY=your_gemini_key
LANGCHAIN_API_KEY=your_langchain_key (optional)
```

3. Run the script:
```bash
uv run rebloggerai.py
```

## Usage

Modify the topic in the `main_d()` function:

```python
input_msg = {
    "topic": "Your Blog Topic Here"
}
```

The generated blog post will be saved as a `.md` file in the current directory.

## Architecture

The system uses a Map-Reduce pattern:
- **Orchestrator**: Plans the blog structure
- **Workers**: Generate individual sections in parallel
- **Reducer**: Combines sections and saves to file

## License

MIT
