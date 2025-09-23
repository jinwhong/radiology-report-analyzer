# Radiology Report Analyzer - Backend

## Overview

The backend is a FastAPI-based API service that processes PDF radiology reports and provides structured data extraction, patient-friendly translations, and impression analysis using LLM services.

## Architecture

### Project Structure

```
backend/
├── app/                    # Application core
│   ├── config.py          # Configuration management
│   ├── dependencies.py    # Dependency injection
│   └── main.py           # FastAPI application
├── api/                   # API layer
│   ├── routers/          # API route handlers
│   │   ├── health.py     # Health check endpoints
│   │   ├── upload.py     # File upload endpoints
│   │   ├── reports.py    # Report management endpoints
│   │   └── llm.py        # LLM service endpoints
│   └── schemas/          # Pydantic models
│       ├── report.py     # Report data models
│       ├── upload.py     # Upload response models
│       └── llm.py        # LLM service models
├── core/                 # Core utilities
│   └── exceptions.py     # Custom exceptions
├── services/             # Business logic layer
│   ├── report_service.py # Report management service
│   ├── pdf_parser.py     # PDF parsing service
│   └── llm/             # LLM services
│       ├── base.py       # LLM base classes
│       ├── service.py    # LLM service manager
│       ├── translation.py # Translation service
│       ├── impression.py  # Impression analysis service
│       └── providers/    # LLM provider implementations
├── tests/               # Test suite
│   ├── conftest.py      # Test configuration
│   ├── unit/           # Unit tests
│   └── integration/    # Integration tests
└── requirements.txt    # Dependencies
```

### Key Components

#### Configuration Management
- Environment-based configuration using Pydantic Settings
- Support for `.env` files
- Separate settings for development, testing, and production

#### API Layer
- Modular router-based architecture
- Proper HTTP status codes and error handling
- OpenAPI/Swagger documentation

#### Service Layer
- Clean separation of business logic
- Dependency injection for testability
- Service-oriented architecture

#### LLM Integration
- Provider-agnostic LLM interface
- Support for OpenAI and Anthropic
- Configurable fallback and retry logic

## Installation

### Prerequisites
- Python 3.8+
- UV package manager (recommended) or pip

### Setup

1. **Install dependencies:**
   ```bash
   # Using UV (recommended)
   uv pip install -r requirements.txt
   
   # Or using pip
   pip install -r requirements.txt
   ```

2. **Configuration:**
   ```bash
   # Copy environment template
   cp .env.example .env
   
   # Edit .env with your settings
   nano .env
   ```

3. **Run the application:**
   ```bash
   # Development mode
   uv run python app/main.py
   
   # Or using uvicorn directly
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Configuration

### Environment Variables

Key environment variables (see `.env.example` for full list):

```bash
# Application
ENVIRONMENT=development
DEBUG=true

# API
BACKEND_CORS_ORIGINS=["http://localhost:3000"]

# LLM Configuration
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
DEFAULT_LLM_PROVIDER=openai
LLM_REQUESTS_PER_MINUTE=180
LLM_REQUESTS_PER_DAY=5000
LLM_TOKENS_PER_MINUTE=90000

# Logging
LOG_LEVEL=INFO
```

### Settings

Configuration is managed through `app/config.py` using Pydantic Settings:

- **Automatic environment variable loading**
- **Type validation and conversion**
- **Default values for development**
- **Separate configurations per environment**

## API Endpoints

### Health Endpoints
- `GET /health` - Basic health check
- `GET /health/ready` - Readiness check

### Upload Endpoints
- `POST /upload` - Upload and process PDF
- `POST /upload/{report_id}/reprocess` - Reprocess existing PDF
- `DELETE /upload/{report_id}` - Delete report

### Report Endpoints
- `GET /reports` - List all reports
- `GET /reports/{report_id}` - Get specific report
- `GET /reports/{report_id}/pdf` - Get original PDF
- `GET /reports/{report_id}/enhanced` - Get enhanced report

### LLM Endpoints
- `GET /llm/status` - Check LLM service status
- `POST /llm/translate/{report_id}` - Translate findings
- `POST /llm/analyze/{report_id}` - Analyze impressions
- `POST /llm/enhance/{report_id}` - Apply full enhancement
- `GET /llm/translation-prompt/{report_id}` - Get translation prompt
- `GET /llm/translation-status/{report_id}` - Check translation status

## Development

### Development Setup

1. **Install development dependencies:**
   ```bash
   uv pip install -r requirements-dev.txt
   ```

2. **Run tests:**
   ```bash
   pytest
   
   # With coverage
   pytest --cov=app --cov=api --cov=services
   ```

3. **Code formatting:**
   ```bash
   # Format code
   black .
   
   # Sort imports
   isort .
   
   # Check style
   flake8 .
   
   # Type checking
   mypy .
   ```

### Adding New Features

1. **Add API endpoints:**
   - Create new router in `api/routers/`
   - Add schemas in `api/schemas/`
   - Include router in `app/main.py`

2. **Add business logic:**
   - Create service in `services/`
   - Add dependency injection in `app/dependencies.py`
   - Add error handling in `core/exceptions.py`

3. **Add tests:**
   - Unit tests in `tests/unit/`
   - Integration tests in `tests/integration/`
   - Update `conftest.py` for fixtures

### Database Integration (Future)

The architecture supports easy database integration:

1. Add database models in `models/`
2. Add database service in `services/database/`
3. Update dependencies for database connections
4. Add migrations in `migrations/`

## Deployment

### Docker Deployment (Recommended)

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Configuration

1. **Set environment variables:**
   ```bash
   ENVIRONMENT=production
   DEBUG=false
   SECRET_KEY=your-secure-secret-key
   ```

2. **Use production ASGI server:**
   ```bash
   gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

## Monitoring

### Logging

- Structured logging with configurable levels
- Request/response logging middleware
- Error tracking with stack traces

### Health Checks

- Basic health endpoint for load balancers
- Readiness check for dependencies
- LLM service status monitoring

### Metrics (Future)

The architecture supports adding metrics:
- Prometheus metrics middleware
- Custom business metrics
- Performance monitoring

## Security

### Current Security Features

- CORS configuration
- Input validation with Pydantic
- Error handling without information leakage
- API key management through environment variables

### Security Considerations

- API authentication (planned)
- Rate limiting with configurable RPM/RPD/TPM guards for LLM calls
- Input sanitization
- File upload validation
- Secure API key storage

## Troubleshooting

### Common Issues

1. **Import errors:**
   - Ensure Python path includes backend directory
   - Check virtual environment activation

2. **LLM service errors:**
   - Verify API keys in environment
   - Check provider availability
   - Review LLM service logs

3. **File processing errors:**
   - Check file permissions on upload/processed directories
   - Verify PDF file format
   - Review PDF parser logs

### Debugging

1. **Enable debug logging:**
   ```bash
   export LOG_LEVEL=DEBUG
   ```

2. **Use FastAPI debug mode:**
   ```bash
   export DEBUG=true
   ```