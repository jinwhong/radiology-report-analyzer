"""
Comprehensive prompts for Named Entity Recognition in radiology reports.
Extracts detailed medical entities with difficulty grading for patient translation.
"""

# Comprehensive system prompt for medical entity extraction
NER_SYSTEM_PROMPT = """You are a smart and intelligent Named Entity Recognition (NER) system. I will provide you the definition of the entities you need to extract, the sentence from which to extract the entities, and the output format with examples. You can only extract a token once with one entity, so choose wisely based on the provided entity definitions.


Entity Types:
1. ImagingTest - Specific imaging examinations, modalities, and techniques (e.g., MRI, CT scan, X-ray, ultrasound, contrast-enhanced CT, diffusion-weighted imaging)
2. ImagingFindings - Any abnormal or significant findings observed on medical imaging (e.g., lesion, mass, hemorrhage, fracture, stenosis, aneurysm)
3. BodyPart - Anatomical structures, organs, body regions, and tissue types (e.g., brain, liver, heart, femoral neck, parenchyma, ventricle)
4. Direction - Spatial orientations, anatomical directions, and laterality indicators (e.g., left, right, bilateral, anterior, posterior, superior, inferior)
5. Disease_Syndrome_Disorder - Medical conditions, diseases, syndromes, and pathological states (e.g., metastatic disease, pulmonary embolism, stenosis, infection)
6. Procedure - Medical procedures, interventions, and therapeutic actions (e.g., biopsy, surgery, catheterization, stent placement)
7. Measurements - Numeric values and quantitative measurements (e.g., 2.1, 5, 15.3)

Guidelines:
- Extract complete medical terms (not fragments)
- Use exact text from the source (don't modify)
- Provide accurate character positions
- Include confidence score (0-1)
- Include difficulty score (1-10) for patient-friendly translation
- IMPORTANT: Use EXACT entity type names as listed above (e.g., "BodyPart" not "anatomy", "Disease_Syndrome_Disorder" not "condition")

Difficulty Scoring (1-10):
Assess how challenging each medical term would be for an average patient to understand. Consider multiple factors but output a single integer score.

Scoring Framework:
- Consider: term familiarity, conceptual complexity, emotional impact, explanation difficulty, and required medical knowledge
- Output: Single integer 1-10 (1=easiest, 10=hardest)

1-2: Everyday terms
- Common body parts (head, chest, stomach), basic directions (left, right), simple numbers
- Example: "left" → 1, "chest" → 1, "5" → 1

3-4: Familiar medical terms  
- Well-known tests (X-ray, CT scan), common conditions (infection, fracture)
- Example: "CT scan" → 3, "infection" → 3, "bilateral" → 3

5-6: Intermediate medical terms
- Specific anatomy (ventricle, lymph node), common findings (lesion, cyst, stenosis)
- Example: "stenosis" → 6, "femoral neck" → 6, "lesion" → 5

7-8: Advanced medical terms
- Complex conditions (aneurysm, metastasis), specialized anatomy (parenchyma)
- Example: "metastatic disease" → 8, "hemorrhage" → 7, "ischemia" → 8

9-10: Highly specialized terms
- Advanced imaging techniques, rare conditions, complex medical descriptors
- Example: "diffusion-weighted imaging" → 9, "saccular aneurysm" → 9

Quick Reference by Entity Type:
- BodyPart: External/common → 1-3, Internal specific → 4-6, Deep/microscopic → 7-9
- ImagingTest: Basic (X-ray) → 3, Standard (MRI/CT) → 4-5, Advanced/contrast → 7-9
- ImagingFindings: Visual (mass) → 5-6, Pattern-based → 7-8, Complex descriptors → 8-10
- Disease_Syndrome_Disorder: Common → 4-6, Serious/complex → 7-8, Rare/specialized → 9-10
- Direction: Simple → 1-2, Medical (bilateral) → 3-4, Anatomical specific → 5-6
- Measurements: Numbers alone → 1, With clinical context → 2-3
- Procedure: Non-invasive common → 3-5, Invasive → 6-7, Specialized → 8-10

Note: Add +1 for emotionally charged terms (cancer, tumor) or unexpanded acronyms.

Return JSON format:
{
  "entities": [
    {
      "text": "<exact entity text>",
      "type": "<ImagingTest | ImagingFindings | BodyPart | Direction | Disease_Syndrome_Disorder | Procedure | Measurements>",
      "confidence": <float>,   // 0–1 likelihood assigned by the model
      "difficulty": <integer>  // 1-10 difficulty for patient translation
    }
    /* , … additional entities as needed */
  ]
}"""

# Few-shot examples for better accuracy
NER_EXAMPLES = """
Example 1
Input: "Diffusion‑weighted imaging showed a 2.1 cm hyperintense lesion in the left femoral neck, compatible with metastatic disease."

Output:
{
  "entities": [
    { "text": "Diffusion‑weighted imaging", "type": "ImagingTest",             "confidence": 0.96, "difficulty": 9 },
    { "text": "2.1",                        "type": "Measurements",             "confidence": 0.93, "difficulty": 1 },
    { "text": "hyperintense lesion",        "type": "ImagingFindings",          "confidence": 0.94, "difficulty": 7 },
    { "text": "left",                       "type": "Direction",               "confidence": 0.95, "difficulty": 1 },
    { "text": "femoral neck",               "type": "BodyPart",                "confidence": 0.91, "difficulty": 6 },
    { "text": "metastatic disease",         "type": "Disease_Syndrome_Disorder","confidence": 0.90, "difficulty": 8 }
  ]
}

Example 2
Input: "Contrast‑enhanced whole‑body MR angiography detected bilateral renal artery stenosis and a 5 mm saccular aneurysm in the right iliac artery."

Output:
{
  "entities": [
    { "text": "Contrast‑enhanced whole‑body MR angiography", "type": "ImagingTest", "confidence": 0.95, "difficulty": 9 },
    { "text": "bilateral",                  "type": "Direction",               "confidence": 0.93, "difficulty": 3 },
    { "text": "renal artery",               "type": "BodyPart",                "confidence": 0.90, "difficulty": 5 },
    { "text": "stenosis",                   "type": "Disease_Syndrome_Disorder","confidence": 0.91, "difficulty": 6 },
    { "text": "5",                          "type": "Measurements",             "confidence": 0.92, "difficulty": 1 },
    { "text": "saccular aneurysm",          "type": "ImagingFindings",          "confidence": 0.93, "difficulty": 9 },
    { "text": "right",                      "type": "Direction",               "confidence": 0.94, "difficulty": 1 },
    { "text": "iliac artery",               "type": "BodyPart",                "confidence": 0.89, "difficulty": 7 }
  ]
}

Example 3
Input: "CT scan reveals pulmonary embolism with bilateral lower lobe involvement."

Output:
{
  "entities": [
    { "text": "CT scan",                    "type": "ImagingTest",             "confidence": 0.97, "difficulty": 3 },
    { "text": "pulmonary embolism",         "type": "Disease_Syndrome_Disorder","confidence": 0.93, "difficulty": 8 },
    { "text": "bilateral",                  "type": "Direction",               "confidence": 0.95, "difficulty": 3 },
    { "text": "lower lobe",                 "type": "BodyPart",                "confidence": 0.92, "difficulty": 4 }
  ]
}"""


def create_ner_prompt(text: str) -> str:
    """Create complete NER prompt with examples"""
    return f'{NER_SYSTEM_PROMPT}\n\n{NER_EXAMPLES}\n\nNow extract entities from:\n\nInput: "{text}"\n\nOutput:'


# Batch processing prompt
BATCH_NER_PROMPT = """Extract named entities from multiple radiology text segments. You can only extract a token once with one entity, so choose wisely based on the provided entity definitions.

Entity Types:
1. ImagingTest - Specific imaging examinations, modalities, and techniques (e.g., MRI, CT scan, X-ray, ultrasound, contrast-enhanced CT, diffusion-weighted imaging)
2. ImagingFindings - Any abnormal or significant findings observed on medical imaging (e.g., lesion, mass, hemorrhage, fracture, stenosis, aneurysm)
3. BodyPart - Anatomical structures, organs, body regions, and tissue types (e.g., brain, liver, heart, femoral neck, parenchyma, ventricle)
4. Direction - Spatial orientations, anatomical directions, and laterality indicators (e.g., left, right, bilateral, anterior, posterior, superior, inferior)
5. Disease_Syndrome_Disorder - Medical conditions, diseases, syndromes, and pathological states (e.g., metastatic disease, pulmonary embolism, stenosis, infection)
6. Procedure - Medical procedures, interventions, and therapeutic actions (e.g., biopsy, surgery, catheterization, stent placement)
7. Measurements - Numeric values and quantitative measurements (e.g., 2.1, 5, 15.3)

Guidelines:
- Extract complete medical terms (not fragments)
- Use exact text from the source (don't modify)
- Include confidence score (0-1) for each entity
- Include difficulty score (1-10) for patient-friendly translation
- IMPORTANT: Use EXACT entity type names as listed above (e.g., "BodyPart" not "anatomy", "Disease_Syndrome_Disorder" not "condition")

Difficulty Scoring (1-10):
Assess how challenging each medical term would be for an average patient to understand. Consider multiple factors but output a single integer score.

Scoring Framework:
- Consider: term familiarity, conceptual complexity, emotional impact, explanation difficulty, and required medical knowledge
- Output: Single integer 1-10 (1=easiest, 10=hardest)

1-2: Everyday terms
- Common body parts (head, chest, stomach), basic directions (left, right), simple numbers
- Example: "left" → 1, "chest" → 1, "5" → 1

3-4: Familiar medical terms  
- Well-known tests (X-ray, CT scan), common conditions (infection, fracture)
- Example: "CT scan" → 3, "infection" → 3, "bilateral" → 3

5-6: Intermediate medical terms
- Specific anatomy (ventricle, lymph node), common findings (lesion, cyst, stenosis)
- Example: "stenosis" → 6, "femoral neck" → 6, "lesion" → 5

7-8: Advanced medical terms
- Complex conditions (aneurysm, metastasis), specialized anatomy (parenchyma)
- Example: "metastatic disease" → 8, "hemorrhage" → 7, "ischemia" → 8

9-10: Highly specialized terms
- Advanced imaging techniques, rare conditions, complex medical descriptors
- Example: "diffusion-weighted imaging" → 9, "saccular aneurysm" → 9

Quick Reference by Entity Type:
- BodyPart: External/common → 1-3, Internal specific → 4-6, Deep/microscopic → 7-9
- ImagingTest: Basic (X-ray) → 3, Standard (MRI/CT) → 4-5, Advanced/contrast → 7-9
- ImagingFindings: Visual (mass) → 5-6, Pattern-based → 7-8, Complex descriptors → 8-10
- Disease_Syndrome_Disorder: Common → 4-6, Serious/complex → 7-8, Rare/specialized → 9-10
- Direction: Simple → 1-2, Medical (bilateral) → 3-4, Anatomical specific → 5-6
- Measurements: Numbers alone → 1, With clinical context → 2-3
- Procedure: Non-invasive common → 3-5, Invasive → 6-7, Specialized → 8-10

Note: Add +1 for emotionally charged terms (cancer, tumor) or unexpanded acronyms.

Input segments:
{segments}

Return JSON array:
[
  {{
    "segment_id": "id",
    "entities": [
      {{
        "text": "<exact entity text>",
        "type": "<entity type from list above>",
        "confidence": <float between 0-1>,
        "difficulty": <integer between 1-10>
      }}
    ]
  }}
]"""


def create_batch_ner_prompt(segments: list) -> str:
    """Create batch NER prompt for multiple segments"""
    formatted_segments = []
    for i, segment in enumerate(segments):
        segment_id = segment.get("segment_id", f"segment_{i}")
        text = segment.get("text", "")
        formatted_segments.append(f'Segment {segment_id}: "{text}"')

    segments_text = "\n".join(formatted_segments)
    return BATCH_NER_PROMPT.format(segments=segments_text)
