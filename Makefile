.PHONY: help setup install test clean run check

help:
	@echo "Deep Research Agent - Available Commands"
	@echo "========================================"
	@echo "make setup    - Create venv and install dependencies"
	@echo "make install  - Install project in development mode"
	@echo "make test     - Run tests"
	@echo "make check    - Verify setup"
	@echo "make clean    - Remove cache and build files"
	@echo "make run      - Run example query"
	@echo ""

setup:
	@echo "Creating virtual environment..."
	python3 -m venv venv
	@echo "Installing dependencies..."
	./venv/bin/pip install --upgrade pip
	./venv/bin/pip install -e .
	./venv/bin/pip install -e ".[dev]"
	@echo "Creating .env file..."
	@test -f .env || cp .env.example .env
	@echo ""
	@echo "✅ Setup complete!"
	@echo "Don't forget to:"
	@echo "  1. Edit .env and add your ANTHROPIC_API_KEY"
	@echo "  2. Activate venv: source venv/bin/activate"
	@echo ""

install:
	pip install -e .
	pip install -e ".[dev]"

test:
	pytest -v

check:
	python3 check_setup.py

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf src/data/cache/*
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

run:
	@echo "Running example query..."
	python src/cli.py run "What is artificial intelligence?"
