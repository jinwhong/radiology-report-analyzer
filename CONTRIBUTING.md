# Contributing to Radiology Report Analyzer

First off, thank you for considering contributing to this project! Every contribution helps make this tool better for patients and healthcare providers.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Pull Request Process](#pull-request-process)
- [Style Guidelines](#style-guidelines)
- [Testing](#testing)

## Code of Conduct

This project adheres to a code of conduct that all contributors are expected to follow. Please be respectful and constructive in all interactions.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR-USERNAME/wholebody-patient-report.git
   cd wholebody-patient-report
   ```
3. **Add upstream remote**:
   ```bash
   git remote add upstream https://github.com/jinwhong/wholebody-patient-report.git
   ```

## Development Setup

### Backend

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
cd backend
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run development server
python run.py
```

### Frontend

```bash
cd frontend
npm install
npm start
```

### System Dependencies

For PDF generation, install WeasyPrint dependencies:

```bash
# macOS
brew install pango gobject-introspection

# Ubuntu/Debian
apt-get install libpango-1.0-0 libpangocairo-1.0-0

# Windows
# See: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows
```

## Making Changes

### Branch Naming

Use descriptive branch names:
- `feature/add-batch-translation` - New features
- `fix/pdf-parsing-error` - Bug fixes
- `docs/update-api-docs` - Documentation
- `refactor/llm-service` - Code refactoring

### Commit Messages

Follow conventional commits format:

```
type(scope): description

[optional body]

[optional footer]
```

Types:
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation
- `style` - Formatting (no code change)
- `refactor` - Code restructuring
- `test` - Adding tests
- `chore` - Maintenance

Examples:
```
feat(llm): add anthropic claude-3 support
fix(pdf): handle corrupted PDF files gracefully
docs(api): update translation endpoint documentation
```

## Pull Request Process

1. **Update your fork**:
   ```bash
   git fetch upstream
   git rebase upstream/master
   ```

2. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes** and commit them

4. **Run tests** to ensure nothing is broken:
   ```bash
   cd backend && pytest
   cd frontend && npm test
   ```

5. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Open a Pull Request** on GitHub

### PR Checklist

- [ ] Code follows the style guidelines
- [ ] Tests pass locally
- [ ] New features include tests
- [ ] Documentation is updated
- [ ] Commit messages follow conventions
- [ ] No unnecessary files included

## Style Guidelines

### Python (Backend)

- **Formatter**: Black (line length: 88)
- **Import Sorting**: isort
- **Linting**: flake8
- **Type Hints**: Required for public functions

```bash
# Format code
black .
isort .

# Check linting
flake8 .

# Type checking
mypy app api services core
```

### TypeScript (Frontend)

- **Style**: ESLint with React rules
- **Components**: Functional components with hooks
- **Types**: Strict mode enabled, avoid `any`

```bash
# Lint
npm run lint

# Type check
npm run type-check
```

### Documentation

- Use docstrings for all public functions
- Keep comments minimal but meaningful
- Update README for new features

## Testing

### Backend Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov=api --cov=services --cov-report=html

# Run specific test file
pytest tests/unit/test_pdf_parser.py -v

# Run tests matching pattern
pytest -k "translation" -v
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm test

# Run with coverage
npm test -- --coverage

# Run once (CI mode)
npm test -- --watchAll=false
```

### Writing Tests

#### Backend Test Example

```python
# tests/unit/test_example.py
import pytest
from unittest.mock import Mock, patch

class TestTranslationService:
    @pytest.fixture
    def service(self):
        return TranslationService()

    def test_translate_finding_success(self, service):
        finding = {"description": "Normal brain parenchyma"}
        result = service.translate(finding)

        assert result.success is True
        assert "brain tissue" in result.patient_friendly_description.lower()

    @pytest.mark.asyncio
    async def test_async_translation(self, service):
        result = await service.translate_async(findings)
        assert result is not None
```

#### Frontend Test Example

```typescript
// src/components/ReportViewer.test.tsx
import { render, screen } from '@testing-library/react';
import ReportViewer from './ReportViewer';

describe('ReportViewer', () => {
  it('renders report title', () => {
    render(<ReportViewer reportId="123" />);
    expect(screen.getByText(/report/i)).toBeInTheDocument();
  });
});
```

## Questions?

Feel free to open an issue for:
- Bug reports
- Feature requests
- Questions about the codebase

Thank you for contributing!
