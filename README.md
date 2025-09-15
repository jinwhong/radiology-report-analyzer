# Radiology Report Analyzer - Patient-Friendly Translation System

## Table of Contents
- [Patient-Friendly Translation Overview](#patient-friendly-translation-overview)
- [Backend Architecture](#backend-architecture)
- [Translation Modes](#translation-modes)
- [Step-by-Step Translation Process](#step-by-step-translation-process)
- [Real-World Examples](#real-world-examples)
- [API Implementation](#api-implementation)
- [Configuration & Deployment](#configuration--deployment)

## Patient-Friendly Translation Overview

The Patient-Friendly Translation System converts complex medical terminology from radiology reports into clear, understandable language for patients while maintaining clinical accuracy. This system addresses the communication gap between medical professionals and patients by providing accessible explanations of medical findings.

### What It Does

- **Translates Medical Jargon**: Converts complex medical terms into simple, patient-friendly language
- **Preserves Clinical Accuracy**: Maintains all original medical terminology in parentheses
- **Provides Context**: Explains medical findings using ICD-10-CM hierarchical medical knowledge
- **Extracts Key Points**: Breaks down complex findings into digestible bullet points
- **Maps Terminology**: Creates explicit mappings between medical terms and patient-friendly equivalents

### Benefits

- **For Patients**: Better understanding of their medical reports, reduced anxiety, improved healthcare engagement
- **For Healthcare Providers**: Reduced time explaining reports, improved patient communication, standardized explanations
- **For Healthcare Systems**: Improved patient satisfaction, reduced follow-up questions, better health literacy

### Translation Philosophy

The system follows strict safety rules:
- Never adds clinical judgments or recommendations not in the original text
- Never suggests what findings "might mean" beyond what's explicitly stated
- Always preserves original medical terminology alongside patient-friendly explanations
- Uses ICD-10-CM medical hierarchy for consistent, contextually appropriate translations

## Backend Architecture

The patient-friendly translation system is built on a modular architecture with clear separation of concerns:

### Core Components

#### 1. Translation Service (`services/llm/translation.py`)
The main translation orchestrator that:
- Manages different translation modes (individual, batch, grouped)
- Handles LLM communication and response parsing
- Implements error handling and fallback mechanisms
- Tracks usage metrics and costs

```python
class TranslationService:
    def __init__(self, translation_mode: str = "grouped"):
        self.translation_mode = translation_mode
        
    async def translate_findings(self, findings: Dict[str, List[Dict[str, Any]]]) -> TranslationResult:
        # Main translation orchestration logic
```

#### 2. LLM Service (`services/llm/service.py`)
Manages AI provider integration:
- Supports multiple LLM providers (OpenAI, Anthropic)
- Handles API authentication and rate limiting
- Provides provider abstraction layer
- Manages token usage and cost tracking

#### 3. Prompt Management (`services/llm/prompts.py`)
Centralized prompt templates:
- Base translation prompts with ICD-10 integration
- Single finding translation prompts
- Batch translation prompts
- Enhanced translation prompts with database context

#### 4. Enhanced Translation Service (`services/llm/enhanced_translation.py`)
Database-aware translation service that:
- Leverages existing translations for consistency
- Applies difficulty-based filtering
- Provides context-aware translations
- Implements caching mechanisms

### Database Integration

The system uses a PostgreSQL database with the following key tables:
- `reports`: Stores processed radiology reports
- `entities`: Medical entity dictionary with translations
- `entity_translations`: Patient-friendly translations with difficulty ratings

## Translation Modes

The system supports three distinct translation modes, each optimized for different use cases:

### 1. Individual Mode
Translates findings one by one with separate LLM requests.

**How It Works:**
```python
async def _translate_individual(self, findings: Dict[str, List[Dict[str, Any]]]) -> TranslationResult:
    for body_part, finding_list in findings.items():
        for finding in finding_list:
            prompt = self.get_single_prompt() + finding["description"]
            response = await llm_service.generate(prompt)
            # Process individual response
```

**Advantages:**
- Highest accuracy for complex findings
- Better error isolation
- Fine-grained control over each translation

**Disadvantages:**
- Higher API costs due to multiple requests
- Slower processing time
- More token overhead from repeated prompts

**Best For:**
- Critical or complex medical findings
- Cases requiring highest translation accuracy
- Debugging translation issues

### 2. Batch Mode
Processes all findings in a single LLM request.

**How It Works:**
```python
async def _translate_batch(self, findings: Dict[str, List[Dict[str, Any]]]) -> TranslationResult:
    batch_input = {}
    for body_part, finding_list in findings.items():
        batch_input[body_part] = [{"description": f["description"]} for f in finding_list]
    
    prompt = self.get_batch_prompt() + "\n" + json.dumps(batch_input, indent=2)
    response = await llm_service.generate(prompt)
    # Process batch response
```

**Advantages:**
- Most cost-effective (single API call)
- Fastest processing for large reports
- Consistent terminology across all findings

**Disadvantages:**
- Risk of response truncation for large reports
- Less accuracy for complex individual findings
- Harder to debug specific translation issues

**Best For:**
- Large reports with many simple findings
- Cost-sensitive deployments
- Routine screening reports

### 3. Grouped Mode (Default)
Translates findings grouped by body part with separate requests per group.

**How It Works:**
```python
async def _translate_grouped(self, findings: Dict[str, List[Dict[str, Any]]]) -> TranslationResult:
    for body_part, finding_list in findings.items():
        group_input = {body_part: [{"description": f["description"]} for f in finding_list]}
        prompt = self.get_batch_prompt() + "\n" + json.dumps(group_input, indent=2)
        response = await llm_service.generate(prompt)
        # Process group response
```

**Advantages:**
- Balanced cost and accuracy
- Good error isolation per body part
- Optimized token usage
- Maintains anatomical context

**Disadvantages:**
- Multiple API calls (but fewer than individual)
- Moderate processing time

**Best For:**
- Most radiology reports (default choice)
- Reports with findings across multiple body regions
- Production deployments requiring balance of cost and accuracy

## Step-by-Step Translation Process

### 1. Report Data Extraction
The process begins when a translation request is received for a specific report ID:

```python
@router.post("/llm/translate/{report_id}")
async def translate_report(report_id: str, request: TranslationRequest):
    # Load report from database
    report = await report_service.get_report(report_id)
    
    # Check if translation already exists (caching)
    if "translated_findings" in report:
        return cached_translation
```

### 2. Finding Preprocessing
Medical findings are extracted and formatted for LLM processing:

```python
# Extract findings from report structure
findings = report.get("findings", {})

# Format: {"body_part": [{"description": "medical finding text"}, ...]}
# Example:
{
    "brain": [
        {"description": "No restricted diffusion. Normal brain parenchyma."},
        {"description": "Small T2 hyperintense foci in periventricular white matter."}
    ],
    "spine": [
        {"description": "Mild degenerative disc disease at L4-L5."}
    ]
}
```

### 3. NER Entity Extraction and Context Building
Before constructing the LLM prompt, the system extracts medical entities and builds translation context:

```python
# Extract entities from all findings using NER service
context_builder = TranslationContextBuilder()
context = await context_builder.build_context(findings)

# The context contains:
# - Existing translations from database
# - Entity types present in the text
# - Entities requiring translation (difficulty >= 6)
# - Examples for consistency
```

**NER Entity Extraction Process:**
```python
async def _extract_entities_from_findings(self, findings: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    entities = []
    for body_part, finding_list in findings.items():
        for finding in finding_list:
            text = finding.get('description', '')
            # Extract entities using NER service
            ner_result = await self.ner_service.extract_entities(text, include_confidence=False)
            
            for entity in ner_result.entities:
                entities.append({
                    'text': entity.text,
                    'type': entity.type,  # ANATOMY, CONDITION, MEASUREMENT, FINDING
                    'difficulty': entity.difficulty  # 1-10 scale
                })
    return entities
```

### 4. LLM Prompt Construction with NER Context
The system constructs detailed prompts with medical context and NER-extracted entities:

```python
# Build enhanced prompt with NER context
if context.existing_translations or context.entities_requiring_translation:
    context_string = context_builder.format_context_for_prompt(context)
    prompt = get_prompt("translation", "enhanced_batch").format(context=context_string)
else:
    prompt = get_prompt("translation", "batch")

# Add the actual findings to translate
prompt += "\n" + json.dumps(batch_input, indent=2)
```

**Context Format Example:**
```
EXISTING TRANSLATIONS TO USE:
• T2 hyperintense foci → bright spots on T2 scan
• periventricular white matter → white matter near brain fluid spaces

ENTITIES REQUIRING TRANSLATION (difficulty ≥ 6):
• degenerative disc disease (Disease_Syndrome_Disorder, difficulty: 8)
• vertebral body marrow signal (ImagingFindings, difficulty: 7)

Instructions:
1. Use the existing translations above when these exact medical terms appear in the text.
2. Create new translations for the entities listed as requiring translation.
3. Do NOT translate entities with difficulty < 6 (common/simple terms).
4. Include all translated entities in the 'entity_translations' field of your response.
```

### 5. API Request to LLM Provider
The formatted prompt with NER context is sent to the configured LLM provider:

```python
# Estimate token usage and adjust limits
estimated_output_tokens = sum(len(finding_list) for finding_list in batch_input.values()) * 250
min_tokens_needed = max(2000, estimated_output_tokens)

# Send request with appropriate token limits
response = await llm_service.generate(prompt)
```

### 6. Response Parsing and Validation
The LLM response is parsed and validated:

```python
try:
    result_data = json.loads(response.content)
    
    # Handle wrapped responses
    if isinstance(result_data, dict) and len(result_data) == 1:
        top_key = list(result_data.keys())[0]
        if top_key in ['response', 'result', 'translations']:
            result_data = result_data[top_key]
    
    # Extract entity translations
    entity_translations = result_data.pop("entity_translations", {})
    
    # Process each body part
    for body_part, translations in result_data.items():
        # Create TranslatedFinding objects
        translated_list.append(TranslatedFinding(
            original_description=original_desc,
            patient_friendly_description=t.get("patient_friendly_description"),
            key_points=t.get("key_points", []),
            sub_region=original_finding.get("sub_region"),
            severity_explanation=t.get("severity_explanation"),
            provider_used=response.provider
        ))

except (json.JSONDecodeError, KeyError) as e:
    # Handle parsing errors with fallback translations
```

### 7. Entity Translation Extraction and Database Update
Medical terminology mappings are extracted and stored, with new translations saved to the database:

```python
# Extract entity translations from LLM response
entity_translations = result_data.pop("entity_translations", {})

# Save new translations to database for future use
if entity_translations:
    await DatabaseService.save_entity_translations(entity_translations, context.entities)
    logger.info(f"Saved {len(entity_translations)} entity translations to database")
```

### 8. Database Storage and Caching
Translations are stored for future use:

```python
# Update report with translations
report["translated_findings"] = translated_findings
report["entity_translations"] = entity_translations
report["_metadata"]["translation_timestamp"] = datetime.utcnow()
report["_metadata"]["llm_provider"] = response.provider

# Save to database
await report_service.save_report(report_id, report)
```

### 9. Error Handling and Fallbacks
Comprehensive error handling ensures system reliability:

```python
# Fallback translation for parsing errors
translated_finding = TranslatedFinding(
    original_description=finding["description"],
    patient_friendly_description=f"Medical finding: {finding['description']}",
    key_points=["Translation not available"],
    sub_region=finding.get("sub_region"),
    severity_explanation=None,
    provider_used="fallback"
)
```

## Real-World Examples

### Example 1: Brain MRI Finding with NER Context

**Original Medical Finding:**
```
"Small T2 hyperintense foci in periventricular white matter, likely representing chronic small vessel ischemic changes. No restricted diffusion."
```

**Step 1: NER Entity Extraction**
```python
# NER extracts the following entities:
entities = [
    {"text": "T2 hyperintense foci", "type": "ImagingFindings", "difficulty": 8},
    {"text": "periventricular white matter", "type": "BodyPart", "difficulty": 7},
    {"text": "chronic small vessel ischemic changes", "type": "Disease_Syndrome_Disorder", "difficulty": 9},
    {"text": "restricted diffusion", "type": "ImagingFindings", "difficulty": 6}
]
```

**Step 2: Database Context Building**
```python
# Check database for existing translations
existing_translations = {
    "T2 hyperintense foci": "bright spots on T2 scan",
    "periventricular white matter": "white matter near brain fluid spaces"
}

# Entities requiring new translation (not in database)
entities_requiring_translation = [
    {"text": "chronic small vessel ischemic changes", "type": "Disease_Syndrome_Disorder", "difficulty": 9},
    {"text": "restricted diffusion", "type": "ImagingFindings", "difficulty": 6}
]
```

**Step 3: Enhanced LLM Prompt with NER Context**
```
You are a medical translator... [base prompt]

EXISTING TRANSLATIONS TO USE:
• T2 hyperintense foci → bright spots on T2 scan
• periventricular white matter → white matter near brain fluid spaces

ENTITIES REQUIRING TRANSLATION (difficulty ≥ 6):
• chronic small vessel ischemic changes (Disease_Syndrome_Disorder, difficulty: 9)
• restricted diffusion (ImagingFindings, difficulty: 6)

Instructions:
1. Use the existing translations above when these exact medical terms appear in the text.
2. Create new translations for the entities listed as requiring translation.
3. Do NOT translate entities with difficulty < 6 (common/simple terms).
4. Include all translated entities in the 'entity_translations' field of your response.

Now translate this finding:
"Small T2 hyperintense foci in periventricular white matter, likely representing chronic small vessel ischemic changes. No restricted diffusion."
```

**Step 4: LLM Response**
```json
{
  "patient_friendly_description": "Small bright spots on T2 scan (T2 hyperintense foci) in the white matter near brain fluid spaces (periventricular white matter). The report suggests these likely represent long-term changes from reduced blood supply to small blood vessels (chronic small vessel ischemic changes). No restricted movement of water molecules (restricted diffusion) seen.",
  "key_points": [
    "Small bright spots (T2 hyperintense foci) seen on T2 imaging",
    "Located in white matter near brain fluid spaces (periventricular)",
    "Report suggests: long-term small blood vessel changes (chronic small vessel ischemic)",
    "No restricted water movement (restricted diffusion) detected"
  ],
  "entity_translations": {
    "T2 hyperintense foci": "bright spots on T2 scan",
    "periventricular white matter": "white matter near brain fluid spaces",
    "chronic small vessel ischemic changes": "long-term small blood vessel changes",
    "restricted diffusion": "restricted movement of water molecules"
  }
}
```

**Step 5: Database Update**
The new translations are saved to the database:
```python
# Save new translations for future use
new_translations = {
    "chronic small vessel ischemic changes": "long-term small blood vessel changes",
    "restricted diffusion": "restricted movement of water molecules"
}
await DatabaseService.save_entity_translations(new_translations)
```

**Final Patient-Friendly Output:**
- **Description**: "Small bright spots on T2 scan (T2 hyperintense foci) in the white matter tissue near the brain's fluid spaces (periventricular white matter). The report suggests these likely represent long-term changes from reduced blood supply to small blood vessels (chronic small vessel ischemic changes). No restricted movement of water molecules (diffusion restriction) seen."
- **Key Points**: 
  - Small bright spots (T2 hyperintense foci) seen on T2 imaging
  - Located in white matter near brain fluid spaces (periventricular)
  - Report suggests: long-term small blood vessel changes (chronic small vessel ischemic)
  - No restricted water movement (diffusion restriction) detected

### Example 2: Liver Finding

**Original Medical Finding:**
```
"8mm T2 hyperintense lesion in hepatic segment VI, demonstrating no enhancement on post-contrast sequences, consistent with hepatic cyst."
```

**LLM Response:**
```json
{
  "patient_friendly_description": "8mm bright spot on T2 scan (T2 hyperintense lesion) in section VI of the liver (hepatic segment VI). This spot does not become brighter after contrast dye injection (no enhancement on post-contrast sequences), which has features typical of a fluid-filled sac (hepatic cyst).",
  "key_points": [
    "8mm bright spot (T2 hyperintense lesion) in liver section VI",
    "Does not brighten with contrast dye (no enhancement)",
    "Features typical of fluid-filled sac (hepatic cyst)"
  ],
  "entity_translations": {
    "T2 hyperintense lesion": "bright spot on T2 scan",
    "hepatic segment VI": "liver section VI",
    "enhancement": "brightening with contrast dye",
    "post-contrast sequences": "images after contrast injection",
    "hepatic cyst": "fluid-filled sac in liver"
  }
}
```

### Example 3: Batch Translation with NER Context

**Original Medical Findings:**
```json
{
  "brain": [
    {"description": "Normal brain parenchyma on all sequences"},
    {"description": "No acute intracranial abnormality"}
  ],
  "spine": [
    {"description": "Mild degenerative disc disease at L4-L5"},
    {"description": "Normal vertebral body marrow signal"}
  ]
}
```

**Step 1: NER Entity Extraction from All Findings**
```python
# NER extracts entities from all findings across body parts:
all_entities = [
    {"text": "brain parenchyma", "type": "BodyPart", "difficulty": 6},
    {"text": "acute intracranial abnormality", "type": "Disease_Syndrome_Disorder", "difficulty": 7},
    {"text": "degenerative disc disease", "type": "Disease_Syndrome_Disorder", "difficulty": 8},
    {"text": "L4-L5", "type": "BodyPart", "difficulty": 4},  # Low difficulty, won't be translated
    {"text": "vertebral body marrow signal", "type": "ImagingFindings", "difficulty": 7}
]
```

**Step 2: Context Building with Database Lookup**
```python
# Check database for existing translations (difficulty >= 6 only)
existing_translations = {
    "brain parenchyma": "brain tissue",
    "degenerative disc disease": "wear-and-tear changes"
}

# Entities requiring translation (high difficulty, not in database)
entities_requiring_translation = [
    {"text": "acute intracranial abnormality", "type": "Disease_Syndrome_Disorder", "difficulty": 7},
    {"text": "vertebral body marrow signal", "type": "ImagingFindings", "difficulty": 7}
]
```

**Step 3: Enhanced Batch Prompt with NER Context**
```
You are a medical translator... [base prompt]

EXISTING TRANSLATIONS TO USE:
• brain parenchyma → brain tissue  
• degenerative disc disease → wear-and-tear changes

ENTITIES REQUIRING TRANSLATION (difficulty ≥ 6):
• acute intracranial abnormality (Disease_Syndrome_Disorder, difficulty: 7)
• vertebral body marrow signal (ImagingFindings, difficulty: 7)

Instructions:
1. Use the existing translations above when these exact medical terms appear in any finding.
2. Create new translations for the entities listed as requiring translation.
3. Do NOT translate entities with difficulty < 6 (these should remain as original medical terms).
4. Include all translated entities in the 'entity_translations' field.

Now translate these findings:
{
  "brain": [
    {"description": "Normal brain parenchyma on all sequences"},
    {"description": "No acute intracranial abnormality"}
  ],
  "spine": [
    {"description": "Mild degenerative disc disease at L4-L5"},
    {"description": "Normal vertebral body marrow signal"}
  ]
}
```

**Step 4: LLM Batch Response**
```json
{
  "brain": [
    {
      "original_description": "Normal brain parenchyma on all sequences",
      "patient_friendly_description": "Normal brain tissue (brain parenchyma) on all imaging sequences",
      "key_points": ["Normal brain tissue (brain parenchyma)", "Normal on all scan types"]
    },
    {
      "original_description": "No acute intracranial abnormality",
      "patient_friendly_description": "No urgent problems inside the skull (acute intracranial abnormality)",
      "key_points": ["No urgent problems inside skull", "No acute findings detected"]
    }
  ],
  "spine": [
    {
      "original_description": "Mild degenerative disc disease at L4-L5",
      "patient_friendly_description": "Mild wear-and-tear changes (degenerative disc disease) in the disc between L4 and L5 vertebrae",
      "key_points": ["Mild wear-and-tear changes at L4-L5 disc", "Degenerative changes in spine"]
    },
    {
      "original_description": "Normal vertebral body marrow signal",  
      "patient_friendly_description": "Normal bone marrow signal (vertebral body marrow signal) in the spine bones",
      "key_points": ["Normal bone marrow signal in spine bones", "No abnormal signal detected"]
    }
  ],
  "entity_translations": {
    "brain parenchyma": "brain tissue",
    "acute intracranial abnormality": "urgent problems inside skull",
    "degenerative disc disease": "wear-and-tear changes",
    "vertebral body marrow signal": "bone marrow signal"
  }
}
```

**Step 5: Database Update and Caching**
```python
# Save new translations to database (from entities_requiring_translation)
new_translations = {
    "acute intracranial abnormality": "urgent problems inside skull",
    "vertebral body marrow signal": "bone marrow signal"
}
await DatabaseService.save_entity_translations(new_translations)

# Note: "brain parenchyma" and "degenerative disc disease" were already in database
# and used from existing_translations, so they don't need to be saved again
```

**Key Benefits of NER Integration:**
- **Consistency**: Reuses existing translations from database for repeated terms
- **Efficiency**: Only translates high-difficulty entities (≥6), leaving simple terms unchanged  
- **Quality**: LLM receives precise guidance on which terms need translation
- **Learning**: New translations are saved to improve future translation quality

## API Implementation

### Translation Endpoint

**POST `/llm/translate/{report_id}`**

Translates medical findings in a radiology report to patient-friendly language.

**Request Schema:**
```python
class TranslationRequest(BaseModel):
    difficulty_threshold: Optional[int] = None
    force_retranslation: Optional[bool] = False
    custom_prompt: Optional[str] = None
```

**Response Schema:**
```python
@dataclass
class TranslationResult:
    success: bool
    translated_findings: Dict[str, List[TranslatedFinding]]
    provider_used: str
    error_message: Optional[str] = None
    entity_translations: Dict[str, str] = None
```

**Example Request:**
```bash
curl -X POST "http://localhost:8000/llm/translate/12345" \
  -H "Content-Type: application/json" \
  -d '{"difficulty_threshold": 6, "force_retranslation": false}'
```

**Example Response:**
```json
{
  "success": true,
  "translated_findings": {
    "brain": [
      {
        "original_description": "Small T2 hyperintense foci in periventricular white matter",
        "patient_friendly_description": "Small bright spots on T2 scan (T2 hyperintense foci) in white matter near brain fluid spaces (periventricular white matter)",
        "key_points": [
          "Small bright spots on T2 imaging",
          "Located near brain fluid spaces"
        ],
        "sub_region": null,
        "severity_explanation": null,
        "provider_used": "openai"
      }
    ]
  },
  "provider_used": "openai",
  "entity_translations": {
    "T2 hyperintense foci": "bright spots on T2 scan",
    "periventricular white matter": "white matter near brain fluid spaces"
  },
  "error_message": null
}
```

### Status Endpoint

**GET `/llm/status`**

Checks LLM service configuration and availability.

**Response:**
```json
{
  "configured": true,
  "available_providers": ["openai", "anthropic"],
  "service_status": {
    "openai": {
      "configured": true,
      "model": "gpt-4-turbo-preview",
      "max_tokens": 4000
    },
    "anthropic": {
      "configured": true,
      "model": "claude-3-sonnet-20240229",
      "max_tokens": 4000
    }
  }
}
```

### Error Handling

The API implements comprehensive error handling:

```python
try:
    result = await translation_service.translate_findings(findings)
    if not result.success:
        raise LLMServiceError(result.error_message)
except FileNotFoundError:
    raise HTTPException(status_code=404, detail=f"Report not found: {report_id}")
except LLMServiceError as e:
    raise HTTPException(status_code=503, detail=f"Translation service error: {str(e)}")
except Exception as e:
    logger.error(f"Unexpected error in translation: {e}")
    raise HTTPException(status_code=500, detail="Internal server error")
```

## Configuration & Deployment

### Environment Variables

Create a `.env` file in the backend directory:

```bash
# LLM Provider Configuration
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here

# Translation Settings
TRANSLATION_MODE=grouped  # Options: individual, batch, grouped
ENTITY_DIFFICULTY_THRESHOLD=6  # Only translate entities with difficulty >= 6
DEFAULT_MAX_TOKENS=4000
ENABLE_TRANSLATION_CACHING=true

# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/wbreport

# Server Configuration
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=info
```

### LLM Provider Setup

#### OpenAI Configuration
```python
# In app/config.py
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
OPENAI_MAX_TOKENS = int(os.getenv("OPENAI_MAX_TOKENS", "4000"))
```

#### Anthropic Configuration
```python
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-sonnet-20240229")
ANTHROPIC_MAX_TOKENS = int(os.getenv("ANTHROPIC_MAX_TOKENS", "4000"))
```

### Translation Mode Selection

Configure the default translation mode:

```python
# In services/llm/translation.py
class TranslationService:
    def __init__(self, translation_mode: str = None):
        self.translation_mode = translation_mode or settings.translation_mode
```

Available modes:
- `individual`: Highest accuracy, highest cost
- `batch`: Lowest cost, risk of truncation
- `grouped`: Balanced approach (recommended)

### Performance Tuning

#### Token Limits
Adjust token limits based on your use case:

```python
# For complex reports with many findings
DEFAULT_MAX_TOKENS = 8000

# For simple screening reports
DEFAULT_MAX_TOKENS = 2000
```

#### Caching Configuration
Enable translation caching to reduce API costs:

```python
ENABLE_TRANSLATION_CACHING = True
CACHE_TRANSLATION_RESULTS = True
```

#### Batch Size Optimization
For grouped mode, optimize batch sizes:

```python
# Recommended: 5-10 findings per body part for optimal balance
MAX_FINDINGS_PER_GROUP = 8
```

### Deployment Commands

#### Development
```bash
# Start backend server
cd backend && python run.py

# With auto-reload for development
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Production
```bash
# Using gunicorn for production
cd backend && gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Using Docker
docker build -t wbreport-backend .
docker run -p 8000:8000 --env-file .env wbreport-backend
```

#### Testing Translation System
```bash
# Test translation endpoint
curl -X POST "http://localhost:8000/llm/translate/{report_id}" \
  -H "Content-Type: application/json" \
  -d '{}'

# Check LLM service status
curl -X GET "http://localhost:8000/llm/status"

# Run translation tests
cd backend && pytest tests/unit/test_enhanced_translation.py -v
```

---

*This documentation covers the comprehensive patient-friendly translation system implementation. For additional technical details, refer to the source code in the `backend/services/llm/` directory.*