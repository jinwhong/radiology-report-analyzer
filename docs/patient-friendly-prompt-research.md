# Research: Best Practices for Patient-Friendly Radiology Report Translation Prompts

## Executive Summary

This document synthesizes academic research, industry guidelines, and current implementation patterns to identify best practices for LLM-based patient-friendly radiology report translation.

---

## 1. Key Research Findings

### Reading Level Requirements

| Source | Recommended Level | Rationale |
|--------|-------------------|-----------|
| AMA/NIH | 6th grade or below | Average American reads at 8th grade level |
| CDC Plain Language | 4th-6th grade | 20% of adults read below 5th grade |
| Academic Studies | 7th-8th grade | Balance between simplicity and information retention |
| Current Radiology Reports | 13th grade (college) | Only 4% meet the 8th grade threshold |

**Key Insight**: Target **6th-8th grade reading level** for optimal comprehension while maintaining clinical accuracy.

### AI-Generated Summary Effectiveness (2025 Research)

From [JMIR Formative Research](https://formative.jmir.org/2025/1/e76097):
- Patient confidence in understanding: **26% → 98%** with AI summaries
- Reading level reduction: **Grade 12.5 → Grade 7.2**
- 83% of radiologists rated summaries as representing originals "extremely" or "very well"
- 67% of patients preferred access to **both** original and simplified versions

### Safety Concerns

From [PMC Research](https://pmc.ncbi.nlm.nih.gov/articles/PMC10524809/):
- **1.12% hallucination rate** in one study
- **7.40% potentially harmful translations**
- Issues identified: 5% missing info, 12% overemphasis, 18% underemphasis
- **Expert verification required** before patient distribution

---

## 2. Prompt Engineering Best Practices

### Effective Prompting Strategies

From [PMC Radiology LLM Guide](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429228/):

| Technique | Best For | Key Benefit |
|-----------|----------|-------------|
| **Zero-shot** | Simple classification | Fast, no examples needed |
| **Few-shot** | Consistent formatting | Better accuracy with examples |
| **Chain-of-Thought** | Complex reasoning | Transparent, verifiable logic |
| **Role-based** | Structured output | Consistent persona/behavior |

### Hallucination Reduction Techniques

1. **Lower temperature settings** - More deterministic outputs
2. **Explicit constraints** - "Only translate what is stated"
3. **Chain-of-thought reasoning** - Makes reasoning transparent
4. **Iterative domain expert review** - Radiologist validation
5. **Structured output format** - JSON reduces format errors

### Prompt Structure Components

```
1. Role Definition - Who the AI is acting as
2. Task Description - What to do
3. Safety Constraints - What NOT to do
4. Format Instructions - Output structure
5. Examples - Few-shot learning samples
6. Input - The actual content to process
```

---

## 3. Current Implementation Comparison

### radiology-report-translation (Simpler Approach)

**Strengths:**
- Clear 9th grade target
- Conversational style
- Bullet points only for abnormal findings
- Concrete terminology mappings
- Natural language output

**Weaknesses:**
- No medical term preservation
- No structured output
- No entity extraction for consistency
- Static terminology guide

### wholebody-patient-report (Current Approach)

**Strengths:**
- Medical term preservation in parentheses
- ICD-10 hierarchical framework
- Structured JSON output
- Entity translation database
- Difficulty-based filtering
- Strong safety constraints

**Weaknesses:**
- More complex output format
- Reading level not explicitly targeted
- No reading level measurement
- Formal tone may feel clinical

---

## 4. Evidence-Based Recommendations

### A. Reading Level Improvements

**Current gap**: Neither project explicitly targets or measures reading level.

**Recommendation**: Add explicit reading level instruction:
```
Target a 6th-8th grade reading level (Flesch-Kincaid Grade 6-8).
Use short sentences (average 15-20 words).
Prefer words with 1-2 syllables when possible.
```

### B. Dual Output Strategy

**Research finding**: 67% of patients prefer both original and simplified versions.

**Recommendation**: Current approach of preserving medical terms in parentheses `"simple explanation (medical term)"` aligns with this preference.

### C. Format Improvements

**Research-backed format elements:**

1. **Lead with most important message** (CDC guideline)
2. **Limit to 3 key messages per finding** (health literacy best practice)
3. **20 words per sentence average** (plain language standard)
4. **1 idea per sentence** (cognitive load reduction)

### D. Safety Enhancements

**Critical additions based on research:**

```
SAFETY RULES:
- Never suggest urgency levels not stated in original
- Never add "should see doctor" unless explicitly stated
- Never use words like "concerning", "worrying", "serious" unless in original
- If uncertain, preserve original phrasing with simple explanation
- Flag any finding where translation confidence is low
```

### E. Structured Validation Prompt

Add self-validation step (chain-of-thought):
```
Before finalizing, verify:
1. Does the translation preserve ALL factual information?
2. Are any new implications or recommendations added? (Should be NO)
3. Is every medical term paired with a simple explanation?
4. Could a 6th grader understand this?
```

---

## 5. Recommended Prompt Template

Based on research synthesis:

```
ROLE: You are a medical translator converting radiology findings into
patient-friendly language while maintaining clinical accuracy.

READING LEVEL:
- Target 6th-8th grade reading level
- Average sentence length: 15-20 words
- Prefer common words (1-2 syllables)

FORMAT RULES:
- Lead with the most important information
- Maximum 3 key points per finding
- Format: "simple explanation (original medical term)"
- Keep all measurements and specific values exact

SAFETY RULES:
- NEVER add interpretations not in original text
- NEVER suggest urgency, worry, or concern unless stated
- NEVER recommend actions or next steps unless stated
- NEVER use emotional language (good/bad/concerning/worrying)
- If a term has multiple meanings, use the most neutral interpretation
- Preserve ALL original medical terms in parentheses

TERMINOLOGY PATTERNS:
- "hyperintense" → "appears bright on this scan type (hyperintense)"
- "lesion" → "spot or area (lesion)"
- "unremarkable" → "appears normal (unremarkable)"
- "no acute" → "no urgent or new (no acute)"
- "likely represents" → "the report suggests this may be (likely represents)"

OUTPUT FORMAT:
{
  "patient_friendly_description": "Simple explanation preserving all medical terms",
  "key_points": ["Point 1 (term)", "Point 2 (term)", "Point 3 (term)"],
  "reading_level_estimate": "6-8",
  "entity_translations": {"term": "simple explanation"}
}

VALIDATION CHECKLIST (apply before output):
[ ] All facts from original preserved
[ ] No new implications added
[ ] Every medical term has parenthetical explanation
[ ] No emotional/judgmental language added
[ ] Reading level appropriate for general public
```

---

## 6. Quality Metrics to Track

Based on research studies:

| Metric | Target | Measurement |
|--------|--------|-------------|
| Flesch-Kincaid Grade | 6-8 | Automated tool |
| Information Retention | >95% | Expert review |
| Hallucination Rate | <1% | Expert review |
| Patient Comprehension | >90% | User testing |
| Medical Term Preservation | 100% | Automated check |

---

## 7. Key Differences Summary

| Aspect | radiology-report-translation | wholebody-patient-report | Research Best Practice |
|--------|------------------------------|--------------------------|------------------------|
| Reading Level | 9th grade | Not specified | 6th-8th grade |
| Term Preservation | Replace terms | Preserve in parentheses | Preserve in parentheses |
| Output Format | Free text | Structured JSON | Structured preferred |
| Safety Constraints | Basic | Comprehensive | Comprehensive |
| Entity Extraction | No | Yes | Yes (for consistency) |
| Validation Step | No | No | Recommended |

---

## 8. Sources

- [JMIR: ChatGPT Radiology Report Summaries](https://formative.jmir.org/2025/1/e76097)
- [PMC: AI for Patient Understanding of Radiology Reports](https://pmc.ncbi.nlm.nih.gov/articles/PMC10524809/)
- [PMC: LLM Strategies for Radiology](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429228/)
- [CDC Plain Language Guidelines](https://www.cdc.gov/health-literacy/php/develop-materials/plain-language.html)
- [AHRQ Health Literacy Toolkit](https://www.ahrq.gov/sites/default/files/wysiwyg/professionals/quality-patient-safety/quality-resources/tools/literacy-toolkit/healthlittoolkit2_tool11.pdf)
- [PMC: Prompt Engineering for Medical Professionals](https://pmc.ncbi.nlm.nih.gov/articles/PMC10585440/)

---

## Next Steps (If Implementation Desired)

1. **Update prompts.py** with explicit reading level targets
2. **Add validation checklist** to prompt structure
3. **Implement reading level measurement** (Flesch-Kincaid)
4. **Add quality metrics tracking** in translation response
5. **Create A/B testing framework** for prompt variations
6. **Develop patient comprehension testing** protocol
