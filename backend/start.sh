#!/bin/bash

# Start script for backend server

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Create data directory for RAG
mkdir -p data

# Run the server
python main.py
