.PHONY: help install backend-install backend-install-dev frontend-install \
        backend-run backend-dev backend-test backend-test-cov backend-format backend-lint backend-check backend-clean \
        frontend-run frontend-build frontend-test frontend-clean \
        dev test-all format-all clean clean-all \
        parse translate process-all process-dir debug-translate \
        db-reset db-clean langfuse-clean \
        quick-start status

# Default target
help:
	@echo "🚀 Radiology Report Analyzer - Available Commands:"
	@echo ""
	@echo "📦 Installation:"
	@echo "  make install              - Install all dependencies"
	@echo "  make backend-install      - Install backend dependencies only"
	@echo "  make frontend-install     - Install frontend dependencies only"
	@echo ""
	@echo "🖥️  Backend Commands:"
	@echo "  make backend-run          - Start backend server"
	@echo "  make backend-dev          - Start backend in development mode"
	@echo "  make backend-test         - Run backend tests"
	@echo "  make backend-test-cov     - Run backend tests with coverage"
	@echo "  make backend-format       - Format backend code (black, isort)"
	@echo "  make backend-lint         - Lint backend code (flake8, mypy)"
	@echo "  make backend-check        - Run format, lint, and tests"
	@echo ""
	@echo "🌐 Frontend Commands:"
	@echo "  make frontend-run         - Start frontend development server"
	@echo "  make frontend-build       - Build frontend for production"
	@echo "  make frontend-test        - Run frontend tests"
	@echo ""
	@echo "📄 PDF Processing Commands:"
	@echo "  make parse FILE=<path>    - Parse a single PDF file"
	@echo "  make translate FILE=<path> - Parse and translate a PDF file"
	@echo "  make process-all          - Process all PDFs in data/input/"
	@echo "  make process-dir DIR=<path> - Process all PDFs in specified directory"
	@echo "  make debug-translate FILE=<path> - Debug translate command issues"
	@echo ""
	@echo "🧹 Cleanup:"
	@echo "  make clean                - Clean all output directories"
	@echo "  make backend-clean        - Clean backend output and cache"
	@echo "  make frontend-clean       - Clean frontend build artifacts"
	@echo "  make db-reset             - Reset database (removes all data)"
	@echo "  make db-clean             - Clean database files only"
	@echo "  make langfuse-clean       - Clean Langfuse Docker volumes"
	@echo ""
	@echo "🔧 Development:"
	@echo "  make dev                  - Start both backend and frontend"
	@echo "  make test-all             - Run all tests (backend + frontend)"
	@echo "  make format-all           - Format all code"
	@echo "  make help                 - Show this help message"

# ========================================
# 📦 Installation Commands
# ========================================

# Install all dependencies
install: backend-install frontend-install
	@echo "✅ All dependencies installed!"

# Install backend dependencies
backend-install:
	@echo "📦 Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "✅ Backend dependencies installed!"

# Install backend development dependencies
backend-install-dev:
	@echo "📦 Installing backend development dependencies..."
	cd backend && pip install -r requirements-dev.txt
	@echo "✅ Backend development dependencies installed!"

# Install frontend dependencies
frontend-install:
	@echo "📦 Installing frontend dependencies..."
	cd frontend && npm install
	@echo "✅ Frontend dependencies installed!"

# ========================================
# 🖥️ Backend Commands
# ========================================

# Start backend server (production-like)
backend-run:
	@echo "🚀 Starting backend server..."
	cd backend && python run.py

# Start backend in development mode with auto-reload
backend-dev:
	@echo "🔧 Starting backend in development mode..."
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run backend tests
backend-test:
	@echo "🧪 Running backend tests..."
	cd backend && python -m pytest

# Run backend tests with coverage
backend-test-cov:
	@echo "🧪 Running backend tests with coverage..."
	cd backend && python -m pytest --cov=app --cov=api --cov=services --cov=core --cov-report=html --cov-report=term

# Format backend code
backend-format:
	@echo "🎨 Formatting backend code..."
	cd backend && python -m black .
	cd backend && python -m isort .
	@echo "✅ Backend code formatted!"

# Lint backend code
backend-lint:
	@echo "🔍 Linting backend code..."
	cd backend && python -m flake8 .
	cd backend && python -m mypy app api services core --ignore-missing-imports
	@echo "✅ Backend code linted!"

# Run all backend quality checks
backend-check: backend-format backend-lint backend-test
	@echo "✅ All backend checks passed!"

# Clean backend output and cache
backend-clean:
	@echo "🧹 Cleaning backend..."
	cd backend && rm -rf __pycache__ .pytest_cache .coverage htmlcov
	cd backend && find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	cd backend && find . -name "*.pyc" -delete
	@echo "✅ Backend cleaned!"

# ========================================
# 🌐 Frontend Commands
# ========================================

# Start frontend development server
frontend-run:
	@echo "🌐 Starting frontend development server..."
	cd frontend && npm start

# Build frontend for production
frontend-build:
	@echo "🏗️ Building frontend for production..."
	cd frontend && npm run build
	@echo "✅ Frontend built!"

# Run frontend tests
frontend-test:
	@echo "🧪 Running frontend tests..."
	cd frontend && npm test

# Clean frontend build artifacts
frontend-clean:
	@echo "🧹 Cleaning frontend..."
	cd frontend && rm -rf build node_modules/.cache
	@echo "✅ Frontend cleaned!"

# ========================================
# 🔧 Development Commands
# ========================================

# Start both backend and frontend (requires terminal multiplexer or separate terminals)
dev:
	@echo "🚀 Starting full development environment..."
	@echo "Note: This will start backend on port 8000 and frontend on port 3000"
	@echo "Backend will be available at: http://localhost:8000"
	@echo "Frontend will be available at: http://localhost:3000"
	@echo "API docs will be available at: http://localhost:8000/docs"
	@echo ""
	@echo "Starting backend in background..."
	cd backend && python run.py &
	@sleep 3
	@echo "Starting frontend..."
	cd frontend && npm start

# Run all tests
test-all: backend-test frontend-test
	@echo "✅ All tests completed!"

# Format all code
format-all: backend-format
	@echo "✅ All code formatted!"

# ========================================
# 🧹 Cleanup Commands
# ========================================

# Clean all output directories and caches (including database)
clean: backend-clean frontend-clean db-clean langfuse-clean
	@echo "🧹 Cleaning all output directories..."
	rm -rf data/output/*.json
	cd backend && rm -rf processed/*.json uploads/*.pdf
	@echo "✅ All directories cleaned!"

# Deep clean - includes node_modules and Python cache
clean-all: clean
	@echo "🧹 Deep cleaning all dependencies and caches..."
	cd frontend && rm -rf node_modules
	cd backend && rm -rf .venv
	@echo "✅ Deep clean completed!"

# ========================================
# 📄 PDF Processing Commands
# ========================================

# Parse a single PDF file using the new backend
parse:
ifndef FILE
	@echo "❌ Error: Please specify a PDF file with FILE=path"
	@echo "Example: make parse FILE=data/input/report.pdf"
	@echo "Example: make parse FILE=/path/to/your/report.pdf"
	@exit 1
endif
	@echo "📄 Parsing PDF file: $(FILE)"
	@if [ ! -f "$(FILE)" ]; then \
		echo "❌ Error: File not found: $(FILE)"; \
		exit 1; \
	fi
	@echo "🔧 Using new backend PDF parser..."
	@FULL_PATH="$$(realpath '$(FILE)')"; \
	cd backend && python scripts/parse_pdf.py "$$FULL_PATH" '../data/output/$(notdir $(basename $(FILE))).json'

# Parse and translate a PDF file using LLM
translate:
ifndef FILE
	@echo "❌ Error: Please specify a PDF file with FILE=path"
	@echo "Example: make translate FILE=data/input/report.pdf"
	@echo "Example: make translate FILE=/path/to/your/report.pdf"
	@exit 1
endif
	@echo "🌐 Parsing and translating PDF file: $(FILE)"
	@if [ ! -f "$(FILE)" ]; then \
		echo "❌ Error: File not found: $(FILE)"; \
		exit 1; \
	fi
	@echo "🔧 Using new backend with LLM translation..."
	@FULL_PATH="$$(realpath '$(FILE)')"; \
	cd backend && python scripts/translate_pdf.py "$$FULL_PATH" '../data/output/$(notdir $(basename $(FILE)))_translated.json'

# Process all PDFs in data/input/ directory
process-all:
	@echo "📁 Processing all PDFs in data/input/ directory..."
	@mkdir -p data/output
	@if [ ! -d "data/input" ]; then \
		echo "❌ Error: data/input directory not found"; \
		echo "💡 Create the directory and add PDF files to process"; \
		exit 1; \
	fi
	@count=0; \
	for pdf in data/input/*.pdf; do \
		if [ -f "$$pdf" ]; then \
			echo "📄 Processing: $$pdf"; \
			$(MAKE) parse FILE="$$pdf"; \
			count=$$((count + 1)); \
		fi; \
	done; \
	if [ $$count -eq 0 ]; then \
		echo "ℹ️  No PDF files found in data/input/"; \
	else \
		echo "✅ Processed $$count PDF files"; \
	fi

# Process all PDFs in a specified directory
process-dir:
ifndef DIR
	@echo "❌ Error: Please specify a directory with DIR=path"
	@echo "Example: make process-dir DIR=/path/to/pdf/directory"
	@echo "Example: make process-dir DIR=data/input"
	@exit 1
endif
	@echo "📁 Processing all PDFs in directory: $(DIR)"
	@mkdir -p data/output
	@if [ ! -d "$(DIR)" ]; then \
		echo "❌ Error: Directory not found: $(DIR)"; \
		exit 1; \
	fi
	@count=0; \
	for pdf in $(DIR)/*.pdf; do \
		if [ -f "$$pdf" ]; then \
			echo "📄 Processing: $$pdf"; \
			$(MAKE) parse FILE="$$pdf"; \
			count=$$((count + 1)); \
		fi; \
	done; \
	if [ $$count -eq 0 ]; then \
		echo "ℹ️  No PDF files found in $(DIR)"; \
	else \
		echo "✅ Processed $$count PDF files from $(DIR)"; \
	fi

# Debug translate command issues
debug-translate:
ifndef FILE
	@echo "❌ Error: Please specify a PDF file with FILE=path"
	@echo "Example: make debug-translate FILE=data/input/report.pdf"
	@exit 1
endif
	@echo "🔍 Debugging translate command for: $(FILE)"
	@echo ""
	./debug_translate.sh "$(FILE)"

# ========================================
# 🎯 Quick Start Commands
# ========================================

# Quick start for development
quick-start:
	@echo "🚀 Quick Start Guide:"
	@echo ""
	@echo "1️⃣  Install dependencies:"
	@echo "   make install"
	@echo ""
	@echo "2️⃣  Set up environment:"
	@echo "   cd backend && cp .env.example .env"
	@echo "   # Edit .env with your API keys"
	@echo ""
	@echo "3️⃣  Start development:"
	@echo "   make dev                 # Start both backend and frontend"
	@echo "   # OR separately:"
	@echo "   make backend-dev         # Backend only"
	@echo "   make frontend-run        # Frontend only"
	@echo ""
	@echo "4️⃣  Access the application:"
	@echo "   Backend API: http://localhost:8000"
	@echo "   API Docs: http://localhost:8000/docs"
	@echo "   Frontend: http://localhost:3000"
	@echo ""
	@echo "🧪 Run tests:"
	@echo "   make backend-test        # Backend tests"
	@echo "   make frontend-test       # Frontend tests"
	@echo "   make test-all           # All tests"
	@echo ""
	@echo "📄 Process PDFs:"
	@echo "   make parse FILE=path/to/file.pdf        # Parse single PDF"
	@echo "   make translate FILE=path/to/file.pdf    # Parse + LLM translate"
	@echo "   make process-all                        # Process all in data/input/"

# Show project status
status:
	@echo "📊 Project Status:"
	@echo ""
	@echo "📁 Backend Structure:"
	@if [ -d "backend/app" ]; then echo "   ✅ New modular structure"; else echo "   ❌ Missing new structure"; fi
	@if [ -d "backend/backup_old_structure" ]; then echo "   📦 Legacy files backed up"; else echo "   ⚠️  No legacy backup"; fi
	@echo ""
	@echo "📁 Frontend Structure:"
	@if [ -d "frontend/src" ]; then echo "   ✅ React frontend available"; else echo "   ❌ Frontend not found"; fi
	@echo ""
	@echo "🔧 Dependencies:"
	@if [ -f "backend/requirements.txt" ]; then echo "   ✅ Backend requirements"; else echo "   ❌ Missing backend requirements"; fi
	@if [ -f "frontend/package.json" ]; then echo "   ✅ Frontend package.json"; else echo "   ❌ Missing frontend package.json"; fi
	@echo ""
	@echo "🚀 Quick commands:"
	@echo "   make backend-run         # Start backend"
	@echo "   make frontend-run        # Start frontend"
	@echo "   make dev                # Start both"

# ========================================
# 🗃️ Database Commands
# ========================================

# Reset the database completely (removes all data)
db-reset:
	@echo "🗃️  Resetting database (this will remove all data)..."
	cd backend && uv run python scripts/reset_database.py --force
	@echo "✅ Database reset completed!"

# Clean database files only (silent operation)
db-clean:
	@echo "🧹 Cleaning database files..."
	cd backend && rm -f wbreport.db wbreport.db-journal wbreport.duckdb
	@echo "✅ Database files cleaned!"

# Clean Langfuse Docker volumes and data
langfuse-clean:
	@echo "🧹 Cleaning Langfuse data..."
	@if command -v docker >/dev/null 2>&1; then \
		if [ -f "langfuse/docker-compose.yml" ]; then \
			echo "⚠️  Stopping Langfuse containers if running and removing volumes..."; \
			cd langfuse && docker compose down -v 2>/dev/null || true; \
			echo "✅ Langfuse data cleaned!"; \
		else \
			echo "ℹ️  Langfuse docker-compose.yml not found, skipping..."; \
		fi; \
	else \
		echo "ℹ️  Docker not found, skipping Langfuse cleanup..."; \
	fi