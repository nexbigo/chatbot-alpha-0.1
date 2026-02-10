# Windows Installation Guide (Python 3.8+)

If you encounter build errors when installing requirements, follow these steps:

## Prerequisites

- **Python 3.8 or higher** (recommended: Python 3.10+)
- **pip** (upgrade to latest: `python -m pip install --upgrade pip`)

## Option 1: Install Build Tools (Recommended)

1. **Install Microsoft Visual C++ Build Tools:**
   - Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Or install "Desktop development with C++" workload in Visual Studio

2. **Install Python development headers:**
   ```bash
   pip install --upgrade pip setuptools wheel
   ```

3. **Then install requirements:**
   ```bash
   pip install -r requirements.txt
   ```

## Option 2: Use Installation Script

Run the provided installation script:
```bash
install_windows.bat
```

This script installs packages step-by-step and handles errors gracefully.

## Option 3: Use Pre-built Wheels (Alternative)

If build tools are not available, try installing packages individually:

```bash
# Install basic packages first
pip install fastapi==0.104.1 uvicorn[standard]==0.24.0 pydantic==1.10.13
pip install python-multipart==0.0.6 sqlalchemy==1.4.46 python-dotenv==1.0.0 aiofiles==23.2.1

# Try installing psycopg2-binary (PostgreSQL adapter)
pip install psycopg2-binary==2.9.9
pip install aiohttp==3.8.0

# If psycopg2-binary fails, you can use SQLite temporarily
# Set DATABASE_URL=sqlite:///./chatbot.db in .env

# Install Qdrant client
pip install qdrant-client==1.7.1

# Install ML packages (these may take longer)
pip install torch==2.0.1 transformers==4.35.0
```

## Option 4: Use Conda (Alternative Package Manager)

Conda often has pre-built binaries:

```bash
conda install -c conda-forge psycopg2
pip install -r requirements.txt
```

## Troubleshooting

### If psycopg2-binary fails:
- You can temporarily use SQLite by setting `DATABASE_URL=sqlite:///./chatbot.db` in `.env`
- Or install PostgreSQL client libraries separately
- Or install Visual C++ Build Tools

### If torch installation fails:
- Try CPU-only version: `pip install torch==2.0.1+cpu --index-url https://download.pytorch.org/whl/cpu`
- Or install from conda: `conda install pytorch==2.0.1 -c pytorch`
- It worked out: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

### If tokenizers fails:
- This is a dependency of transformers
- Try: `pip install tokenizers==0.14.0 --no-build-isolation`

### If httptools fails:
- This is optional for uvicorn (provides better performance)
- You can use uvicorn without it: remove `[standard]` from uvicorn line in requirements.txt
