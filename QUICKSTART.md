# Quick Start Guide

## Prerequisites

- Python 3.6
- Node.js 14+ and npm
- (Optional) CUDA-capable GPU for faster local model inference

## 5-Minute Setup

### Backend

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Backend will run on `http://localhost:8000`

### Frontend

```bash
cd frontend
npm install
npm start
```

Frontend will run on `http://localhost:3000`

## First Use

1. Open `http://localhost:3000` in your browser
2. Select a model from the dropdown (top right)
3. Type a message and press Enter
4. Your conversation will be saved automatically

## Adding Documents to RAG

Create a Python script:

```python
from core.rag import RAGEngine

rag = RAGEngine()
documents = [
    "Your first document content here...",
    "Your second document content here...",
]
rag.add_documents(documents)
```

## Troubleshooting

**Qwen3 model not loading?**
- Set `QWEN3_MODEL_PATH` in `.env` file
- Or use OpenAI models instead

**RAG not working?**
- Ensure `data/` directory exists
- Add documents using the script above

**Port already in use?**
- Backend: Change port in `main.py` (line with `uvicorn.run`)
- Frontend: Set `PORT=3001 npm start`
