@echo off
REM Windows installation script for Python 3.8+

echo Installing Python packages for Windows (Python 3.8+)...
echo.

REM Verify Python version
python --version
echo.

REM First, try to install build essentials
echo Step 1: Installing build tools...
python -m pip install --upgrade pip setuptools wheel

echo.
echo Step 2: Installing core web framework packages...
pip install fastapi==0.104.1
pip install "uvicorn[standard]==0.24.0"
pip install pydantic==1.10.13
pip install python-multipart==0.0.6
pip install starlette==0.27.0

echo.
echo Step 3: Installing database packages...
pip install sqlalchemy==1.4.46
pip install psycopg2-binary==2.9.9 || (
    echo WARNING: psycopg2-binary failed to install.
    echo You may need to install Visual C++ Build Tools.
    echo For now, you can use SQLite by setting DATABASE_URL=sqlite:///./chatbot.db in .env
)

echo.
echo Step 4: Installing utility packages...
pip install python-dotenv==1.0.0
pip install aiofiles==23.2.1
pip install httptools==0.6.1
pip install aiohttp==3.8.0

echo.
echo Step 5: Installing ML/AI packages (this may take a while)...
echo Installing NumPy and SciPy...
pip install numpy==1.24.3
pip install scipy==1.10.1

echo Installing PyTorch...
pip install torch==2.0.1 || (
    echo WARNING: torch installation failed.
    echo Try CPU-only version: pip install torch==2.0.1+cpu --index-url https://download.pytorch.org/whl/cpu
    @REM pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

)

echo Installing transformers and tokenizers...
pip install tokenizers==0.15.0
pip install transformers==4.35.0 || echo WARNING: transformers installation failed

echo Installing OpenAI client...
pip install openai==1.3.5

echo.
echo Step 6: Installing vector database client...
pip install qdrant-client==1.7.0 || (
    echo WARNING: qdrant-client failed to install.
    echo Check your internet connection and try again.
)

echo.
echo Installation complete!
echo.
echo If some packages failed, see INSTALL_WINDOWS.md for troubleshooting.
