# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Radiology Report Analyzer that processes PDF radiology reports and provides:
- PDF parsing and structured data extraction
- Patient-friendly translations of medical findings via LLM
- Analysis of impressions for follow-up detection
- Named Entity Recognition (NER) for medical entities
- Web interface for viewing and managing reports

## Architecture

### Backend (FastAPI + Python)
- **app/main.py**: FastAPI application entry point
- **api/routers/**: API endpoint definitions (upload, reports, llm, ner, health)
- **api/schemas/**: Pydantic models for request/response validation
- **services/**: Business logic layer
  - **pdf_parser.py**: PDF parsing using pdfplumber
  - **report_service.py**: Report management and storage
  - **llm/**: LLM integration (OpenAI/Anthropic) with translation and impression analysis
  - **ner/**: Named Entity Recognition for medical entities (ANATOMY, CONDITION, MEASUREMENT, FINDING)
- **core/**: Core utilities and exception handling
- **tests/**: Unit and integration tests

### Frontend (React + TypeScript)
- **App.tsx**: Main router with routes for Dashboard, Upload, ReportViewer, TranslationViewer
- **components/**: React components for different views
- **services/api.ts**: API client for backend communication
- Uses React Scripts 5.0.1 with TypeScript 4.9.5

### Database Storage Options
The application supports four database scenarios:

1. **DuckDB Only**: Columnar analytics database, ideal for data analysis workloads
   - URL format: `duckdb:///./wbreport.duckdb`
   - Best for: Analytics, reporting, data science workflows
   - Benefits: Fast analytical queries, efficient storage

2. **PostgreSQL Only**: Production-grade relational database
   - URL format: `postgresql://user:password@localhost:5432/wbreport`
   - Best for: Production environments, concurrent access
   - Benefits: ACID compliance, scalability, robust feature set

3. **SQLite Only**: Lightweight file-based database
   - URL format: `sqlite:///./wbreport.db`
   - Best for: Local development, simple deployments
   - Benefits: Zero configuration, embedded, portable

4. **Fallback (File Storage)**: JSON files in `processed/` directory
   - No database URL configured
   - Best for: Simple setups, debugging, minimal dependencies
   - Benefits: Human-readable, version controllable

### Data Flow
1. PDF uploaded via frontend → Backend stores in `uploads/`
2. Backend parses PDF → Structured data saved to chosen storage (database or JSON)
3. Optional LLM enhancement (translation/analysis/NER) → Enhanced data
4. Frontend fetches and displays processed data

## Development Commands

### Backend Development
```bash
# Install dependencies (using uv package manager)
uv pip install -r backend/requirements.txt
uv pip install -r backend/requirements-dev.txt  # For development tools

# Run backend server
cd backend && python run.py
# OR for development with auto-reload
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
cd backend && pytest
cd backend && pytest --cov=app --cov=api --cov=services --cov=core --cov-report=html

# Code quality
cd backend && black .           # Format code
cd backend && isort .           # Sort imports
cd backend && flake8 .          # Lint code
cd backend && mypy app api services core --ignore-missing-imports  # Type checking

# Combined quality check
make backend-check              # Runs format, lint, and tests
```

### Frontend Development
```bash
# Install dependencies
cd frontend && npm install

# Run development server (port 3001)
cd frontend && npm start

# Build for production
cd frontend && npm run build

# Run tests
cd frontend && npm test
```

### Quick Development Commands (from project root)
```bash
# Install all dependencies
make install

# Start full stack development
make dev                        # Starts both backend (8000) and frontend (3001)

# Run all tests
make test-all

# Format all code
make format-all

# Clean build artifacts
make clean                      # Clean outputs
make clean-all                  # Deep clean including node_modules
```

## PDF Processing Commands

```bash
# Parse single PDF
make parse FILE=path/to/report.pdf

# Parse and translate with LLM
make translate FILE=path/to/report.pdf

# Process all PDFs in data/input/
make process-all

# Process PDFs in custom directory
make process-dir DIR=/path/to/pdfs

# Debug translation issues
make debug-translate FILE=path/to/report.pdf
```

## Environment Variables

Create a `.env` file in the backend directory:
```
# LLM Configuration
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here

# Database Configuration - Choose ONE of the four scenarios:

# Scenario 1: DuckDB Only (Recommended for analytics workloads)
# DATABASE_URL=duckdb:///./wbreport.duckdb

# Scenario 2: PostgreSQL Only (Production databases)
# DATABASE_URL=postgresql://user:password@localhost:5432/wbreport

# Scenario 3: SQLite Only (Local development)
# DATABASE_URL=sqlite:///./wbreport.db

# Scenario 4: Fallback - JSON File Storage (No database, files only)
# DATABASE_URL=

# Database settings
DATABASE_ECHO=false
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10

# Server Configuration (optional)
HOST=0.0.0.0
PORT=8000
RELOAD=false
LOG_LEVEL=info

# File Storage (optional)
UPLOAD_DIR=uploads
PROCESSED_DIR=processed
MAX_UPLOAD_SIZE=10485760  # 10MB default
```

## API Endpoints

### Report Management
- `POST /upload` - Upload and process PDF
- `GET /reports` - List all reports
- `GET /reports/{id}` - Get report data
- `GET /reports/{id}/pdf` - Get original PDF
- `DELETE /reports/{id}` - Delete report

### LLM Enhancement
- `POST /reports/{id}/translate` - Translate findings to patient-friendly language
- `POST /reports/{id}/analyze` - Analyze impressions for follow-ups
- `POST /reports/{id}/enhance` - Apply both translation and analysis
- `GET /llm/status` - Check LLM service status

### Named Entity Recognition
- `POST /reports/{id}/extract-entities` - Extract medical entities from report
- `GET /ner/entity-types` - Get supported entity types

### Health & Monitoring
- `GET /health` - Health check endpoint
- `GET /docs` - Auto-generated OpenAPI documentation
- `GET /redoc` - Alternative API documentation

## Testing

### Backend Testing
```bash
cd backend
pytest                          # Run all tests
pytest tests/unit              # Unit tests only
pytest tests/integration       # Integration tests only
pytest -v                      # Verbose output
pytest --cov                   # With coverage report
```

### Frontend Testing
```bash
cd frontend
npm test                       # Run tests in watch mode
npm test -- --coverage         # With coverage report
npm test -- --watchAll=false   # Run once and exit
```

## Data Structures

### RadiologyReport Schema
```json
{
  "patient": {
    "name": "string",
    "dob": "date",
    "mrn": "string"
  },
  "exam": {
    "date": "datetime",
    "type": "string",
    "location": "string"
  },
  "clinical_info": "string",
  "findings": {
    "body_part": ["finding1", "finding2"]
  },
  "impressions": ["impression1", "impression2"],
  "summary": {
    "total_findings": "number",
    "total_impressions": "number",
    "has_follow_up": "boolean"
  },
  "_metadata": {
    "parsed_at": "datetime",
    "report_id": "uuid",
    "file_name": "string"
  }
}
```

### Enhanced Report Additional Fields
```json
{
  "translated_findings": {
    "body_part": ["patient-friendly description"]
  },
  "enhanced_impressions": [
    {
      "original": "string",
      "analysis": "string",
      "urgency": "routine|urgent|immediate",
      "follow_up_required": "boolean"
    }
  ],
  "entities": [
    {
      "text": "string",
      "type": "ANATOMY|CONDITION|MEASUREMENT|FINDING",
      "context": "string",
      "confidence": 0.95
    }
  ]
}
```

## Code Style Guidelines

### Python (Backend)
- Use Black for formatting (line length: 88)
- Use isort for import sorting
- Follow PEP 8 conventions
- Type hints required for public functions
- Docstrings for all classes and public methods

### TypeScript (Frontend)
- React functional components with hooks
- TypeScript strict mode enabled
- Props interfaces for all components
- Avoid any type - use proper typing

## MCP (Model Context Protocol) Rules

- Use context7 MCP when the user requests code examples, setup or configuration steps, or library/API documentation
- Use mcp-shrimp-task-manager when task planning or execution is needed for the project
- Use serena tools for code navigation and editing

## Recent Updates

### NER Implementation (Latest)
- Added Named Entity Recognition service for extracting medical entities
- Entity types: ANATOMY, CONDITION, MEASUREMENT, FINDING
- Integrated with existing LLM infrastructure
- New API endpoints for entity extraction

### Backend Refactoring (v2.0)
- Migrated from single-file to modular architecture
- Implemented dependency injection pattern
- Added comprehensive test coverage
- Improved error handling and logging

## Project Dependencies

### Python (3.12.1+)
- FastAPI 0.116.0+ - Web framework
- Pydantic 2.10.1+ - Data validation
- PDFPlumber 0.11.7+ - PDF parsing
- OpenAI 1.93.3+ - OpenAI API client
- Anthropic 0.57.1+ - Anthropic API client
- Uvicorn 0.35.0+ - ASGI server
- SQLAlchemy 2.0+ - Database ORM with async support
- AsyncPG 0.29.0+ - PostgreSQL async driver
- AIOSQLite 0.19.0+ - SQLite async driver
- DuckDB 0.9.0+ - DuckDB database engine
- DuckDB-Engine 0.9.0+ - DuckDB SQLAlchemy integration
- Alembic 1.13.0+ - Database migrations
- Pytest - Testing framework (dev)
- Black, isort, flake8, mypy - Code quality tools (dev)

### Node.js
- React 19.1.0 - UI framework
- TypeScript 4.9.5 - Type safety
- React Router 7.6.3 - Routing
- Axios 1.10.0 - HTTP client
- React PDF 10.0.1 - PDF viewing
- React Dropzone 14.3.8 - File upload