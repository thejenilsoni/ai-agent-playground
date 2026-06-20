#!/usr/bin/env bash
# Setup script for AI Agent Playground

echo "Setting up AI Agent Playground..."

# Setup backend
echo "Setting up backend..."
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
mkdir -p ../data ../uploads
cd ..

# Setup frontend
echo "Setting up frontend..."
cd frontend
npm install
cd ..

echo ""
echo "Setup complete!"
echo "Run ./scripts/dev.sh to start development servers"
