# Radiology Report Analyzer

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![React 19](https://img.shields.io/badge/react-19.1-61dafb.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116+-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> Transform complex radiology reports into clear, patient-friendly language using AI-powered translation.

## Overview

The Radiology Report Analyzer is a full-stack application that processes PDF radiology reports and provides:

- **PDF Parsing** - Extract structured data from radiology PDFs
- **Patient-Friendly Translation** - Convert medical jargon to plain language via LLM
- **Medical Entity Recognition** - Identify and categorize medical terms (NER)
- **Impression Analysis** - Detect follow-up recommendations and urgency levels
- **Beautiful PDF Export** - Generate patient-friendly report documents

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- PostgreSQL (or SQLite for development)
- WeasyPrint system dependencies (`brew install pango` on macOS)

### Backend Setup

```bash
# Clone repository
git clone https://github.com/jinwhong/wholebody-patient-report.git
cd wholebody-patient-report

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
cd backend
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys and database URL

# Run server
python run.py
```

### Frontend Setup

```bash
# In a new terminal
cd frontend
npm install
npm start
```

The application will be available at:
- **Frontend**: http://localhost:3001
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │Dashboard │  │  Upload  │  │  Report  │  │ Patient Portal   │ │
│  │          │  │   PDF    │  │  Viewer  │  │ (Friendly View)  │ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │ REST API
┌─────────────────────────────────────────────────────────────────┐
│                       Backend (FastAPI)                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │  Upload  │  │ Reports  │  │   LLM    │  │       NER        │ │
│  │  Router  │  │  Router  │  │  Router  │  │     Router       │ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────────┘ │
│                              │                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                      Services Layer                       │   │
│  │  PDF Parser │ Report Service │ LLM Service │ NER Service │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Database (PostgreSQL)                  │   │
│  │         Reports │ Entities │ Translations                │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Features

### PDF Processing Pipeline

1. **Upload** - Accept PDF radiology reports
2. **Parse** - Extract text and structure using pdfplumber
3. **Analyze** - Identify body parts, findings, and impressions
4. **Translate** - Convert to patient-friendly language via LLM
5. **Export** - Generate beautiful PDF reports

### Translation Modes

| Mode | Description | Best For |
|------|-------------|----------|
| `individual` | One LLM call per finding | Highest accuracy |
| `batch` | All findings in one call | Cost efficiency |
| `grouped` | Per body-part calls | Balanced (default) |

### Entity Recognition

The NER system identifies:
- **ANATOMY** - Body parts and structures
- **CONDITION** - Diseases and disorders
- **MEASUREMENT** - Sizes, volumes, counts
- **FINDING** - Imaging observations

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/upload` | Upload PDF report |
| `GET` | `/reports` | List all reports |
| `GET` | `/reports/{id}` | Get report details |
| `POST` | `/llm/translate/{id}` | Translate findings |
| `POST` | `/ner/extract` | Extract entities |
| `GET` | `/health` | Health check |

### Example: Translate a Report

```bash
curl -X POST "http://localhost:8000/llm/translate/abc123" \
  -H "Content-Type: application/json" \
  -d '{"difficulty_threshold": 6}'
```

Response:
```json
{
  "success": true,
  "translated_findings": {
    "brain": [{
      "original_description": "Small T2 hyperintense foci...",
      "patient_friendly_description": "Small bright spots on the scan...",
      "key_points": ["Small bright spots detected", "Common finding"]
    }]
  }
}
```

## Configuration

### Environment Variables

```bash
# LLM Configuration
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
DEFAULT_LLM_PROVIDER=openai

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/wbreport

# Server
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=info
```

See `backend/.env.example` for all options.

## Development

### Running Tests

```bash
# Backend tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm test
```

### Code Quality

```bash
# Format Python code
cd backend && black . && isort .

# Lint
cd backend && flake8 .

# Type checking
cd backend && mypy app api services core
```

### Project Structure

```
wholebody-patient-report/
├── backend/
│   ├── api/              # API routers and schemas
│   ├── app/              # FastAPI application
│   ├── core/             # Core utilities
│   ├── services/         # Business logic
│   │   ├── llm/          # LLM translation
│   │   ├── ner/          # Entity recognition
│   │   └── pdf_templates/ # PDF generation
│   └── tests/            # Test suites
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   └── services/     # API client
│   └── public/
├── docs/                 # Documentation
└── README.md
```

## Documentation

- [MVP Product Requirements](docs/mvp-prd.md)
- [QA Test Plan & Results](docs/QA-PLAN.md)
- [LLM Translation API](docs/llm-translation-api.md)
- [Translation Process](docs/translation-process-overview.md)

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://reactjs.org/) - Frontend library
- [pdfplumber](https://github.com/jsvine/pdfplumber) - PDF parsing
- [WeasyPrint](https://weasyprint.org/) - PDF generation
- [OpenAI](https://openai.com/) / [Anthropic](https://anthropic.com/) - LLM providers

---

<p align="center">
  Built with care for better patient communication
</p>
