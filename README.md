# AI Chatbot with Memory Orchestration

A full-stack AI chatbot application similar to ChatGPT/Qwen Chat, featuring long-term and short-term memory orchestration, RAG (Retrieval Augmented Generation), and support for multiple LLM models including local Qwen3.

## Features

### Core Features
- **Memory Orchestration**: Short-term (in-memory) and long-term (database) memory management
- **Auto-summarized Titles**: Conversation sessions automatically get summarized titles
- **Multiple LLM Models**: Support for local Qwen3, RAG-enabled models, and OpenAI API models
- **RAG Integration**: Retrieval Augmented Generation for enhanced context-aware responses
- **Custom Filter Logic**: Model-specific routing and filtering on top of RAG layer

### Frontend Features
- **Model Selection**: Choose from available LLM models
- **Reactions**: React to AI responses with:
  - Good/Bad answer feedback
  - Copy to clipboard
  - Read aloud (text-to-speech)
  - Regenerate answer
  - Report message
  - Branch conversation in new chat
- **Conversation History**: Sidebar with all conversations and auto-summarized titles
- **Session Management**: Create, view, and delete conversation sessions

## Tech Stack

- **Backend**: Python 3.8+, FastAPI, SQLAlchemy, Transformers, Qdrant
- **Frontend**: React 17.0.2, Axios
- **Database**: PostgreSQL (`chatbot` database on localhost by default)
- **Vector DB (RAG)**: Qdrant (local by default, can be remote)
- **LLM**: Qwen3 (local), OpenAI API support

## Project Structure

```
chatbot-alpha-0.1/
├── backend/
│   ├── api/
│   │   └── routes/
│   │       ├── chat.py          # Chat endpoints
│   │       ├── sessions.py       # Session management
│   │       └── reactions.py      # Reaction handling
│   ├── core/
│   │   ├── memory.py            # Memory orchestration
│   │   ├── llm_router.py        # LLM routing logic
│   │   ├── rag.py               # RAG engine
│   │   ├── qwen3_software.py      # Local Qwen3 integration
│   │   └── qwen3_math.py        # Local Qwen3 integration
│   ├── database/
│   │   └── models.py            # Database models
│   ├── main.py                  # FastAPI application
│   └── requirements.txt         # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── services/           # API services
│   │   └── App.js              # Main app component
│   └── package.json            # Node dependencies
└── README.md
```

## Setup Instructions

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create virtual environment (Python 3.8+):**
   ```bash
   python3.8 -m venv venv
   # On Windows:
   # python -m venv venv
   ```

3. **Activate virtual environment:**
   ```bash
   # On Linux/Mac:
   source venv/bin/activate
   # On Windows:
   venv\Scripts\activate
   ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and set:
   - `OPENAI_API_KEY` (optional, for OpenAI models)
   - `QWEN3_MODEL_PATH` (optional, defaults to Qwen/Qwen2.5-0.5B-Instruct)
   - `DATABASE_URL` (optional, defaults to local PostgreSQL `chatbot` DB)
   - `QDRANT_URL` (optional, defaults to `http://localhost:6333`)
   - `QDRANT_API_KEY` (optional, only if your Qdrant is secured)

6. **Initialize database:**
   The database will be automatically created on first run.

7. **Run the backend server:**
   ```bash
   python main.py
   ```
   
   Or using uvicorn directly:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

   The API will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Configure API URL (optional):**
   Create `.env` file:
   ```
   REACT_APP_API_URL=http://localhost:8000
   ```

4. **Start development server:**
   ```bash
   npm start
   ```

   The frontend will be available at `http://localhost:3000`

## Usage

### Starting the Application

1. Start the backend server (from `backend/` directory):
   ```bash
   python main.py
   ```

2. Start the frontend (from `frontend/` directory):
   ```bash
   npm start
   ```

3. Open your browser and navigate to `http://localhost:3000`

### Using the Chatbot

1. **Select a Model**: Use the model selector in the header to choose your preferred LLM
2. **Start Chatting**: Type a message and press Enter (or Shift+Enter for new line)
3. **View History**: All conversations are saved in the sidebar with auto-generated titles
4. **React to Messages**: Click the "⋮" button on AI responses to access reaction options
5. **Manage Sessions**: Create new chats, delete old ones, or branch conversations

### Adding Documents to RAG

To add documents to the RAG index, you can use the Python API:

```python
from core.rag import RAGEngine

rag = RAGEngine()
documents = [
    "Your document text here...",
    "Another document...",
]
rag.add_documents(documents)
```

## API Endpoints

### Chat
- `POST /api/chat/` - Send a message and get AI response
- Request body: `{ "message": "text", "session_id": "optional", "model_id": "qwen3-software" }`

### Sessions
- `GET /api/sessions/` - Get all sessions
- `GET /api/sessions/{session_id}` - Get session details
- `DELETE /api/sessions/{session_id}` - Delete a session
- `POST /api/sessions/{session_id}/branch` - Branch from a message

### Reactions
- `POST /api/reactions/messages/{message_id}/reactions` - Add reaction
- `GET /api/reactions/messages/{message_id}/reactions` - Get reactions
- `POST /api/reactions/messages/{message_id}/regenerate` - Regenerate message

### Models
- `GET /api/models` - Get available LLM models

## Memory Orchestration

The system uses a two-tier memory approach:

1. **Short-term Memory**: Last 20 messages kept in memory for fast access
2. **Long-term Memory**: Older messages stored in database, retrieved when needed

When short-term memory exceeds the limit, older messages are automatically moved to long-term storage.

## RAG (Retrieval Augmented Generation)

The RAG engine:
- Uses sentence transformers for embeddings
- Qdrant as the vector database for efficient similarity search
- Automatically indexes and retrieves relevant documents
- Can be enhanced with custom filtering logic

## Model Routing

The LLM router supports:
- **qwen3-software**: Direct local Qwen3 model
- **qwen3-math**: Direct local Qwen3 model
- **qwen3-rag**: Qwen3 with RAG context enhancement
- **qwen3-analysis**: Direct local Qwen3 model
- **qwen3-medical**: Direct local Qwen3 model
- **qwen3-choice**: Direct local Qwen3 model

## Development

### Backend Development

- API documentation available at `http://localhost:8000/docs` (Swagger UI)
- Alternative docs at `http://localhost:8000/redoc`

### Frontend Development

- Hot reload enabled in development mode
- API proxy configured to `http://localhost:8000`

## Troubleshooting

### Qwen3 Model Not Loading
- Ensure `QWEN3_MODEL_PATH` is set correctly
- Check that the model is downloaded and accessible
- The system will fall back to mock responses if model fails to load

### RAG Issues
- Ensure Qdrant is running (default: `http://localhost:6333`)
- Check `QDRANT_URL` / `QDRANT_API_KEY` in `.env` if using a remote/secured instance

### Database Issues
- Ensure PostgreSQL is running locally with a `chatbot` database
- Check `DATABASE_URL` in `.env` (default: `postgresql://postgres:postgres@localhost:5432/chatbot`)

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
