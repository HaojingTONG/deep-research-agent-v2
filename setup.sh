#!/bin/bash
# Setup script for Deep Research Agent

echo "Setting up Deep Research Agent..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -e .

# Install dev dependencies
echo "Installing development dependencies..."
pip install -e ".[dev]"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  Please edit .env and add your ANTHROPIC_API_KEY"
    echo ""
fi

# Create data directories
echo "Creating data directories..."
mkdir -p src/data/runs src/data/cache

echo ""
echo "✅ Setup complete!"
echo ""
echo "To activate the virtual environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To run the CLI:"
echo "  python src/cli.py run \"Your research question\""
echo ""
echo "Or install it as a command:"
echo "  pip install -e ."
echo "  research run \"Your research question\""
