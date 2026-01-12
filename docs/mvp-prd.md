# Whole Body MRI Patient-Friendly Report MVP
## Product Requirements Document

---

## 1. Problem Statement

### Market Context
- Whole body MRI market is growing rapidly (led by US startups like Prenuvo, Ezra)
- Premium health screening centers in Korea are starting to adopt whole body MRI
- Patients pay $2,499+ but receive reports filled with medical jargon they cannot understand

### Core Problem
Patients want to know:
- **"Am I okay?"** (seeking reassurance)
- **"Is there something wrong?"** (if there's a problem, I want to act fast)

Current radiology reports fail to answer these fundamental questions.

### Customer Segments

**Primary (B2B): Imaging Centers / Health Screening Centers**
- Premium centers offering whole body MRI services
- Current state: Manual creation of patient-friendly explanations → time-consuming, inconsistent quality
- Need: Generate consistent, high-quality patient explanations quickly

**Secondary (B2C): Patients**
- Paid premium prices for screening but struggle to understand results
- Internet searches lead to anxiety-inducing information
- Need: Clear understanding of whether they're okay or not

---

## 2. Product Vision

### Definition
A product that helps patients understand their whole body MRI results and feel reassured about their health.

### Core Values
1. **Reassurance over Explanation** - Not just translating medical terms, but answering "Am I okay?"
2. **Experience over Tool** - Efficiency tool for centers, reassurance experience for patients
3. **Framework over Data** - Delivering not just data, but "how to interpret this"

---

## 3. MVP Scope (Target: End of January 2026)

### In Scope

| Feature | Description | Priority |
|---------|-------------|----------|
| Report Input | PDF upload or text paste | P0 |
| Patient-Friendly Translation | LLM translation to elementary school level language | P0 |
| Urgency Classification | Each finding marked with "should I worry now?" indicator | P0 |
| Doctor Edit Interface | Free-form full text editor for generated content | P0 |
| Doctor Delete Function | Ability to remove unnecessary findings | P0 |
| Final Approval | Doctor reviews and approves before export | P0 |
| PDF Export | Branded patient report download | P0 |
| Simple Authentication | ID/Password login for doctors | P0 |

### Out of Scope (Phase 2+)
- Patient Portal (patient login to view results)
- Email/notification delivery to patients
- Longitudinal comparison reports
- Center-specific tone/style customization
- Multi-language support
- Direct patient payment (B2C)

---

## 4. User Stories

### 4.1 Imaging Center Radiologist/Staff

**Story 1: Upload Radiology Report**
> "As a radiologist, I want to upload a patient's whole body MRI report PDF and have the system automatically generate patient-friendly explanations, so I don't have to manually create explanation materials."

**Acceptance Criteria:**
- Can upload PDF via drag-and-drop or click-to-browse
- Can paste text directly as alternative
- Patient-friendly explanation generated within 30 seconds of upload
- Loading state displayed during generation

**Story 2: Review Translation Results**
> "As a radiologist, I want to see the generated patient explanation side-by-side with the original report, so I can verify accuracy."

**Acceptance Criteria:**
- Original report and patient-friendly explanation displayed side by side
- Findings grouped by body region (Head, Spine, Abdomen, etc.)
- Each finding shows urgency level (Normal/Mild/Attention/Urgent)
- Urgency levels color-coded for quick scanning

**Story 3: Edit Explanations**
> "As a radiologist, I want to edit any inaccurate or improvable parts of the generated explanation, because AI isn't perfect."

**Acceptance Criteria:**
- Each finding's patient-friendly text editable via text area
- Key points can be added/edited/removed
- Urgency level can be changed
- Changes saved automatically or via explicit save button

**Story 4: Delete Findings**
> "As a radiologist, I want to remove findings that don't need to be communicated to the patient, such as trivial findings or those that might cause unnecessary anxiety."

**Acceptance Criteria:**
- Delete button next to each finding
- Confirmation dialog before deletion
- Deleted findings excluded from final report
- (Optional) Deleted findings can be restored

**Story 5: Approve and Download PDF**
> "As a radiologist, I want to finalize my edits, approve the report, and download a PDF to give to the patient."

**Acceptance Criteria:**
- "Preview" button shows final report appearance
- "Approve & Download" button generates PDF
- PDF includes center name and logo
- PDF filename includes patient name and exam date

**Story 6: Login**
> "As a radiologist, I need to log in to use the system, for patient data security."

**Acceptance Criteria:**
- Login with username and password
- Cannot access upload/edit pages without login
- Logout button available
- Auto-redirect to login when session expires

---

## 5. Feature Specifications

### 5.1 Report Input (Upload/Input)

#### 5.1.1 PDF Upload
**Input:**
- PDF file (max 10MB)
- Supported format: Text-based PDF (scanned image PDF in Phase 2)

**Processing:**
1. Extract text from PDF (using pdfplumber or similar)
2. Parse report structure:
   - Patient information (name, DOB, MRN)
   - Exam information (date, type, referring location)
   - Findings - grouped by body region
   - Impressions/Conclusions
3. Send structured data to LLM translation service

**Output:**
- Parsed report structure (JSON)
- Upload success/failure message

#### 5.1.2 Text Paste
**Input:**
- Report text (plain text)
- Maximum 50,000 characters

**Processing:**
- Same parsing logic as PDF upload

#### 5.1.3 UI Specification
```
┌─────────────────────────────────────────────────────┐
│  Upload Radiology Report                            │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │                                             │   │
│  │     📄 Drag & drop PDF here                │   │
│  │        or click to browse                  │   │
│  │                                             │   │
│  │     [Choose File]                          │   │
│  │                                             │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  ─────────────────── OR ────────────────────       │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ Paste your radiology report text here...   │   │
│  │                                             │   │
│  │                                             │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│                              [Start Translation]   │
└─────────────────────────────────────────────────────┘
```

### 5.2 Patient-Friendly Translation

#### 5.2.1 Translation Rules

**Reading Level:**
- Target: Elementary school upper grades (11-12 years old)
- Flesch-Kincaid Grade Level 6-8

**Translation Principles:**
1. Replace medical terms with simple language, but preserve original term in parentheses
   - Example: "bright spots (T2 hyperintense foci)"
2. Maintain neutral tone to avoid unnecessary patient anxiety
3. NEVER add diagnoses or treatment recommendations
4. NEVER add interpretations or judgments not in the original

**Urgency Classification:**
| Level | Label | Color | Meaning |
|-------|-------|-------|---------|
| 1 | Normal | Green | Nothing to worry about, normal finding |
| 2 | Note | Yellow | Good to know, but not urgent |
| 3 | Discuss | Orange | Recommend discussing with doctor |
| 4 | Urgent | Red | Should consult specialist as soon as possible |

#### 5.2.2 LLM Prompt Structure

```
System Prompt:
You are an expert at translating radiology reports into patient-friendly language.

Rules:
1. Use simple language that an 11-year-old can understand
2. After simple explanations, include original medical terms in parentheses
3. Do NOT add content not in the original
4. Do NOT make diagnoses or treatment recommendations
5. Only use anxiety-inducing words ("concerning", "serious", "dangerous") if they appear in the original
6. Rate each finding's urgency from 1-4

Output Format:
{
  "body_part": "Head",
  "findings": [
    {
      "original": "Original finding text",
      "patient_friendly": "Patient-friendly explanation",
      "key_points": ["Key point 1", "Key point 2"],
      "urgency": 1,
      "urgency_label": "Normal"
    }
  ]
}
```

#### 5.2.3 Translation Result Data Structure

```typescript
interface TranslatedReport {
  report_id: string;
  patient: {
    name: string;
    dob: string;
    mrn: string;
  };
  exam: {
    date: string;
    type: string;
    location: string;
  };
  sections: TranslatedSection[];
  impressions: TranslatedImpression[];
  metadata: {
    created_at: string;
    translated_at: string;
    llm_provider: string;
    is_approved: boolean;
    approved_at?: string;
    approved_by?: string;
  };
}

interface TranslatedSection {
  body_part: string;  // "Head", "Spine", "Abdomen", "Pelvis", etc.
  findings: TranslatedFinding[];
}

interface TranslatedFinding {
  id: string;
  original_text: string;
  patient_friendly_text: string;
  key_points: string[];
  urgency: 1 | 2 | 3 | 4;
  urgency_label: "Normal" | "Note" | "Discuss" | "Urgent";
  is_deleted: boolean;
  edited_at?: string;
}

interface TranslatedImpression {
  id: string;
  original_text: string;
  patient_friendly_text: string;
  urgency: 1 | 2 | 3 | 4;
  follow_up_required: boolean;
  is_deleted: boolean;
}
```

### 5.3 Doctor Edit Interface (Editor)

#### 5.3.1 Edit Screen Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  [← List]  John Smith - 2026.01.10 Whole Body MRI    [Preview]  │
├─────────────────────────────────────────────────────────────────┤
│ [Head] [Spine] [Abdomen] [Pelvis] [Conclusions]    ← Tab Navigation
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────┬──────────────────────────────────┐   │
│  │ Original Report      │ Patient-Friendly Version         │   │
│  ├──────────────────────┼──────────────────────────────────┤   │
│  │ BRAIN: No restricted │ ┌────────────────────────────┐   │   │
│  │ diffusion. Normal    │ │ Your brain scan shows      │   │   │
│  │ brain parenchyma...  │ │ normal results. The brain  │   │   │
│  │                      │ │ tissue (brain parenchyma)  │   │   │
│  │                      │ │ appears healthy.           │   │   │
│  │                      │ └────────────────────────────┘   │   │
│  │                      │                                  │   │
│  │                      │ Key Points:                      │   │
│  │                      │ • Normal brain tissue ✏️ ❌     │   │
│  │                      │ • No abnormalities ✏️ ❌        │   │
│  │                      │ [+ Add point]                    │   │
│  │                      │                                  │   │
│  │                      │ Urgency: [🟢 Normal ▼]           │   │
│  │                      │                                  │   │
│  │                      │           [Delete Finding]       │   │
│  └──────────────────────┴──────────────────────────────────┘   │
│                                                                 │
│  ─────────────────────────────────────────────────────────────  │
│                                                                 │
│  ┌──────────────────────┬──────────────────────────────────┐   │
│  │ Next finding...      │ ...                              │   │
│  └──────────────────────┴──────────────────────────────────┘   │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│            [Save Draft]                [Approve & Download PDF] │
└─────────────────────────────────────────────────────────────────┘
```

#### 5.3.2 Edit Functions Detail

**Text Editing:**
- Full patient-friendly text editable via textarea
- Real-time character count display
- No markdown support (plain text only)

**Key Points Editing:**
- Inline editing of existing points
- Delete point (❌ button)
- Add new point ([+ Add point] button)
- Drag to reorder (optional)

**Urgency Change:**
- Dropdown to select from 4 levels
- Color updates immediately on change

**Finding Deletion:**
- [Delete Finding] button click
- Confirmation dialog: "Delete this finding? It will not appear in the final report."
- Deleted findings shown dimmed or hidden in UI
- Deletion can be undone (trash concept)

#### 5.3.3 Save Logic

**Auto-save:**
- Save automatically after 2 seconds of no input
- Show save status indicator (💾 Saving... → ✓ Saved)

**Manual Save:**
- [Save Draft] button for explicit save
- Success toast message on save

**Data Storage:**
- Database or JSON file
- Original translation preserved (not overwritten)
- Edited version stored separately

### 5.4 Preview and Approval

#### 5.4.1 Preview Modal

**Purpose:**
- See final report appearance before patient receives it
- Final review before PDF download

**UI:**
```
┌─────────────────────────────────────────────────────────────────┐
│  Report Preview                                      [X Close]  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                                                         │   │
│  │              [CENTER LOGO]                              │   │
│  │                                                         │   │
│  │         Whole Body MRI Results                          │   │
│  │                                                         │   │
│  │  Patient: John Smith                                    │   │
│  │  Exam Date: January 10, 2026                            │   │
│  │                                                         │   │
│  │  ─────────────────────────────────────────────────     │   │
│  │                                                         │   │
│  │  📋 Results Summary                                     │   │
│  │                                                         │   │
│  │  🟢 Normal findings: 12                                 │   │
│  │  🟡 Notes: 2                                            │   │
│  │  🟠 Discuss with doctor: 1                              │   │
│  │                                                         │   │
│  │  ─────────────────────────────────────────────────     │   │
│  │                                                         │   │
│  │  🧠 Head                                                │   │
│  │                                                         │   │
│  │  ✓ Your brain scan shows normal results...             │   │
│  │                                                         │   │
│  │  (continued...)                                         │   │
│  │                                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   [← Back to Edit]                      [Approve & Download PDF]│
└─────────────────────────────────────────────────────────────────┘
```

#### 5.4.2 Approval Process

1. Click [Approve & Download PDF]
2. Confirmation dialog: "Approve this report? You can still edit after approval."
3. Approval processing:
   - `is_approved = true`
   - `approved_at = current timestamp`
   - `approved_by = logged in user`
4. PDF generation and download starts
5. Success message: "Report approved. PDF download starting."

### 5.5 PDF Export - REPORT DESIGN REQUIREMENTS

#### 5.5.1 Design Philosophy

**CRITICAL: The PDF report is the primary deliverable patients receive. It must convey:**

1. **Modern & Professional** - Clean, contemporary design that feels current, not dated
2. **Trustworthy & Authoritative** - Premium feel that justifies the $2,499+ price point
3. **Reassuring & Calming** - Visual design that reduces anxiety, not increases it
4. **Clear & Accessible** - Information hierarchy that's immediately scannable

#### 5.5.2 Design Specifications

**Color Palette:**
```
Primary:
- Deep Navy (#1a365d) - Trust, authority, professionalism
- White (#ffffff) - Clean, clinical, clarity

Accents:
- Soft Sage (#9CAF88) - Calming, natural, health
- Warm Cream (#FAF8F5) - Comfortable, premium, approachable

Urgency Colors (used sparingly):
- Normal: Soft Green (#7FB069) - Reassurance
- Note: Muted Gold (#D4A84B) - Gentle attention
- Discuss: Warm Terra (#D4896A) - Soft alert
- Urgent: Deep Rose (#C75B39) - Clear action needed
```

**Typography:**
```
Headlines:
- Modern serif font (e.g., Fraunces, Playfair Display)
- Conveys established authority and trustworthiness

Body Text:
- Clean sans-serif (e.g., Inter, Source Sans Pro)
- Optimized for readability at various sizes

Korean Support:
- Noto Sans KR or Pretendard
- Must support mixed Korean/English content seamlessly
```

**Layout Principles:**
```
- Generous white space (minimum 60px margins)
- Clear visual hierarchy
- Large, readable type sizes (minimum 11pt body)
- Breathing room between sections
- Subtle dividers, not heavy lines
- Professional icons (not emoji) for urgency indicators
```

#### 5.5.3 PDF Structure & Design

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│                                                                 │
│                        [CENTER LOGO]                            │
│                                                                 │
│                                                                 │
│            ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━                  │
│                                                                 │
│                                                                 │
│               YOUR WHOLE BODY MRI RESULTS                       │
│                                                                 │
│                                                                 │
│    ┌─────────────────────────────────────────────────────┐     │
│    │                                                     │     │
│    │  Patient         John Smith                         │     │
│    │  Date of Birth   March 15, 1980                     │     │
│    │  Exam Date       January 10, 2026                   │     │
│    │  Center          Premium Imaging Center             │     │
│    │                                                     │     │
│    └─────────────────────────────────────────────────────┘     │
│                                                                 │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                                                                 │
│     AT A GLANCE                                                 │
│     ───────────                                                 │
│                                                                 │
│     This examination reviewed 15 areas of your body.           │
│                                                                 │
│                                                                 │
│     ┌───────────────────────────────────────────────┐          │
│     │                                               │          │
│     │   ● Normal findings                    12     │          │
│     │   ◐ Items to note                       2     │          │
│     │   ◉ Discuss with your doctor            1     │          │
│     │                                               │          │
│     └───────────────────────────────────────────────┘          │
│                                                                 │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                                                                 │
│     HEAD                                                        │
│     ────                                                        │
│                                                                 │
│     ● NORMAL                                                    │
│                                                                 │
│       Your brain scan shows normal, healthy results.            │
│       The brain tissue (brain parenchyma) appears               │
│       completely normal. The water movement test                │
│       (diffusion imaging) shows no abnormalities.               │
│                                                                 │
│       Key Points                                                │
│       ─ Brain tissue appears healthy                            │
│       ─ No abnormalities detected                               │
│       ─ No follow-up needed                                     │
│                                                                 │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│     SPINE                                                       │
│     ─────                                                       │
│                                                                 │
│     ◐ NOTE                                                      │
│                                                                 │
│       Mild wear-and-tear changes (degenerative changes)         │
│       were noted at the L4-L5 level of your lower back.         │
│       This is very common and typically associated with         │
│       normal aging.                                             │
│                                                                 │
│       Key Points                                                │
│       ─ Common age-related changes                              │
│       ─ Usually does not require treatment                      │
│       ─ Mention to your doctor if you have back pain            │
│                                                                 │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│     (Additional body regions...)                                │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                                                                 │
│     SUMMARY & CONCLUSIONS                                       │
│     ──────────────────────                                      │
│                                                                 │
│     ● Overall, your scan shows healthy, normal results          │
│       across most areas examined.                               │
│                                                                 │
│     ◐ A small fluid-filled sac (cyst) was noted in your        │
│       right kidney. These are very common and typically         │
│       benign. Routine follow-up during your regular             │
│       check-ups is recommended.                                 │
│                                                                 │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                                                                 │
│     ┌─────────────────────────────────────────────────────┐    │
│     │                                                     │    │
│     │  IMPORTANT NOTE                                     │    │
│     │                                                     │    │
│     │  This report is designed to help you understand     │    │
│     │  your results. For accurate diagnosis and any       │    │
│     │  treatment decisions, please consult with your      │    │
│     │  physician.                                         │    │
│     │                                                     │    │
│     └─────────────────────────────────────────────────────┘    │
│                                                                 │
│                                                                 │
│            ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━                  │
│                                                                 │
│                     Premium Imaging Center                      │
│                  Contact: +1 (555) 123-4567                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 5.5.4 Design Elements Detail

**Header Section:**
- Center logo prominently displayed (recommended: 150-200px width)
- Elegant horizontal rule
- Report title in premium serif typography
- Patient information in clean, organized card format

**Summary Section:**
- "At a Glance" provides immediate overview
- Count visualization using subtle symbols (not emoji)
- Gives patients instant reassurance before detailed reading
- Background color: subtle warm cream

**Findings Sections:**
- Clear body region headers
- Urgency indicator using refined symbols:
  - ● (filled circle) for Normal
  - ◐ (half circle) for Note
  - ◉ (target) for Discuss
  - ◎ (double circle) for Urgent
- Patient-friendly text with medical terms in parentheses
- Key points as clean bulleted list with em-dash bullets

**Footer:**
- Important disclaimer in bordered box
- Center branding and contact information
- Subtle, not overwhelming

#### 5.5.5 PDF Generation Requirements

**Technical Specifications:**
- Page size: A4 (210 × 297 mm)
- Margins: 20mm top/bottom, 25mm left/right
- Print-optimized (CMYK-safe colors)
- Font embedding for consistent rendering
- Multi-page support with consistent headers

**Branding Options:**
- Center logo (image upload, recommended: PNG/SVG)
- Center name (text input)
- Contact information (optional)
- Accent color customization (Phase 2)

**File Naming:**
- Standard: `MRI_Results_JohnSmith_20260110.pdf`
- Anonymized: `MRI_Results_Anonymous_20260110.pdf`

#### 5.5.6 Export Options UI

```
┌─────────────────────────────────────────────────────┐
│  Export PDF                                         │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Center Information                                 │
│  ─────────────────                                  │
│                                                     │
│  Center Name                                        │
│  ┌───────────────────────────────────────────┐     │
│  │ Premium Imaging Center                    │     │
│  └───────────────────────────────────────────┘     │
│                                                     │
│  Logo                                               │
│  ┌───────────────────────────────────────────┐     │
│  │  [logo.png]              [Choose File]    │     │
│  └───────────────────────────────────────────┘     │
│                                                     │
│  Contact (optional)                                 │
│  ┌───────────────────────────────────────────┐     │
│  │ +1 (555) 123-4567                         │     │
│  └───────────────────────────────────────────┘     │
│                                                     │
│  Options                                            │
│  ───────                                            │
│                                                     │
│  ☐ Anonymize patient information                   │
│  ☐ Include original medical terminology            │
│                                                     │
├─────────────────────────────────────────────────────┤
│                [Cancel]     [Download PDF]          │
└─────────────────────────────────────────────────────┘
```

### 5.6 Authentication

#### 5.6.1 Login Screen

```
┌─────────────────────────────────────────────────────┐
│                                                     │
│                                                     │
│           ┌─────────────────────────┐              │
│           │                         │              │
│           │    [Application Logo]   │              │
│           │                         │              │
│           └─────────────────────────┘              │
│                                                     │
│              Radiology Report Analyzer              │
│                                                     │
│                                                     │
│           ┌───────────────────────────┐            │
│           │ Username                  │            │
│           └───────────────────────────┘            │
│                                                     │
│           ┌───────────────────────────┐            │
│           │ Password                  │            │
│           └───────────────────────────┘            │
│                                                     │
│           ⚠️ Invalid username or password           │
│                                                     │
│           ┌───────────────────────────┐            │
│           │         Sign In           │            │
│           └───────────────────────────┘            │
│                                                     │
│                                                     │
└─────────────────────────────────────────────────────┘
```

#### 5.6.2 Authentication Requirements

**MVP Scope:**
- Username/password authentication
- Password stored with bcrypt hashing
- JWT token-based sessions (7-day expiry)
- Roles: admin, doctor

**Role Permissions:**
| Role | Permissions |
|------|-------------|
| admin | All features + user management (Phase 2) |
| doctor | Upload, edit, approve, download |

**Protected Routes:**
- `/` (Dashboard) - Login required
- `/upload` - Login required
- `/edit/:reportId` - Login required
- Patient PDF is link-share only (no login required)

#### 5.6.3 Initial Users

Hardcoded accounts for MVP:
```
admin / admin123 (role: admin)
doctor / doctor123 (role: doctor)
```

---

## 6. Technical Architecture

### 6.1 System Overview

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Browser   │────▶│   FastAPI   │────▶│   LLM API   │
│   (React)   │◀────│   Backend   │◀────│ (OpenAI/    │
└─────────────┘     └─────────────┘     │  Anthropic) │
                          │             └─────────────┘
                          ▼
                    ┌─────────────┐
                    │  Database   │
                    │ (PostgreSQL/│
                    │   SQLite)   │
                    └─────────────┘
```

### 6.2 Backend (FastAPI + Python)

**Directory Structure:**
```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Configuration (env vars)
│   └── dependencies.py      # Dependency injection
├── api/
│   ├── routers/
│   │   ├── auth.py          # Authentication API
│   │   ├── upload.py        # Upload API
│   │   ├── reports.py       # Report CRUD API
│   │   └── export.py        # PDF export API
│   └── schemas/
│       ├── auth.py          # Auth schemas
│       ├── report.py        # Report schemas
│       └── translation.py   # Translation schemas
├── services/
│   ├── pdf_parser.py        # PDF parsing
│   ├── translation.py       # LLM translation
│   ├── pdf_generator.py     # PDF generation
│   └── auth.py              # Auth service
├── database/
│   ├── models.py            # SQLAlchemy models
│   └── connection.py        # DB connection
└── requirements.txt
```

**API Endpoints:**

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | /auth/login | Login | - |
| POST | /auth/logout | Logout | ✓ |
| GET | /auth/me | Current user | ✓ |
| POST | /upload | Upload PDF/text and translate | ✓ |
| GET | /reports | List reports | ✓ |
| GET | /reports/:id | Report detail | ✓ |
| PUT | /reports/:id | Save report edits | ✓ |
| DELETE | /reports/:id/findings/:findingId | Delete finding | ✓ |
| POST | /reports/:id/approve | Approve report | ✓ |
| POST | /reports/:id/export-pdf | Generate and download PDF | ✓ |

### 6.3 Frontend (React + TypeScript)

**Directory Structure:**
```
frontend/src/
├── App.tsx                  # Routing
├── contexts/
│   └── AuthContext.tsx      # Auth state management
├── components/
│   ├── ProtectedRoute.tsx   # Auth guard
│   ├── Header.tsx           # Common header
│   └── common/              # Common UI components
├── pages/
│   ├── Login/
│   │   └── Login.tsx        # Login page
│   ├── Dashboard/
│   │   └── Dashboard.tsx    # Dashboard (report list)
│   ├── Upload/
│   │   └── Upload.tsx       # Upload page
│   └── Editor/
│       ├── Editor.tsx       # Edit page
│       ├── FindingEditor.tsx
│       ├── PreviewModal.tsx
│       └── ExportModal.tsx
├── services/
│   └── api.ts               # API client
└── types/
    └── index.ts             # TypeScript type definitions
```

**Routing:**
| Path | Component | Auth Required |
|------|-----------|---------------|
| /login | Login | - |
| / | Dashboard | ✓ |
| /upload | Upload | ✓ |
| /edit/:reportId | Editor | ✓ |

### 6.4 Database Schema

```sql
-- Users table
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  username VARCHAR(100) UNIQUE NOT NULL,
  hashed_password VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'doctor',
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  last_login TIMESTAMP WITH TIME ZONE
);

-- Reports table
CREATE TABLE reports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  -- Patient information
  patient_name VARCHAR(255),
  patient_dob VARCHAR(50),
  patient_mrn VARCHAR(100),

  -- Exam information
  exam_date VARCHAR(50),
  exam_type VARCHAR(255),
  exam_location VARCHAR(255),

  -- Original and translated data (JSON)
  original_text TEXT,           -- Original report text
  parsed_data JSONB,            -- Parsed structure
  translated_data JSONB,        -- Translation results

  -- Status
  is_approved BOOLEAN DEFAULT FALSE,
  approved_at TIMESTAMP WITH TIME ZONE,
  approved_by VARCHAR(255),

  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE,
  created_by UUID REFERENCES users(id)
);
```

**translated_data JSONB Structure:**
```json
{
  "sections": [
    {
      "body_part": "Head",
      "findings": [
        {
          "id": "uuid",
          "original_text": "...",
          "patient_friendly_text": "...",
          "key_points": ["...", "..."],
          "urgency": 1,
          "urgency_label": "Normal",
          "is_deleted": false,
          "edited_at": "2026-01-10T10:00:00Z"
        }
      ]
    }
  ],
  "impressions": [
    {
      "id": "uuid",
      "original_text": "...",
      "patient_friendly_text": "...",
      "urgency": 2,
      "follow_up_required": false,
      "is_deleted": false
    }
  ]
}
```

---

## 7. Implementation Plan

### Phase 1: Foundation (Days 1-2)

**Backend:**
1. FastAPI project setup
2. Database model definitions (User, Report)
3. Auth service implementation (login, JWT)
4. Auth middleware/dependencies

**Frontend:**
1. React project setup
2. AuthContext implementation
3. Login page implementation
4. ProtectedRoute component

**Verification:**
- [ ] Login succeeds with admin/admin123
- [ ] Dashboard access redirects to login when not authenticated
- [ ] Logout works correctly

### Phase 2: Upload and Translation (Days 3-4)

**Backend:**
1. PDF parsing service (pdfplumber)
2. LLM translation service (OpenAI/Anthropic)
3. Upload API endpoint
4. Report save logic

**Frontend:**
1. Upload page (drag-and-drop + text input)
2. Upload progress indicator
3. Navigation to Editor after completion

**Verification:**
- [ ] PDF upload extracts text successfully
- [ ] Text paste upload works
- [ ] LLM translation results visible
- [ ] Translation saved to database

### Phase 3: Edit Functionality (Days 5-6)

**Backend:**
1. Report detail API
2. Report edit save API
3. Finding delete API

**Frontend:**
1. Editor page layout
2. FindingEditor component (text edit, key points, urgency)
3. Finding delete functionality
4. Auto-save logic

**Verification:**
- [ ] Original/translation displayed side by side
- [ ] Text edit and save works
- [ ] Key points add/remove works
- [ ] Urgency change works
- [ ] Finding delete and restore works

### Phase 4: Preview and PDF Export (Days 7-8)

**Backend:**
1. PDF generation service (WeasyPrint)
2. PDF download API
3. Approval API

**Frontend:**
1. PreviewModal implementation
2. ExportModal (branding options)
3. Approval and download flow

**Verification:**
- [ ] Preview modal shows final appearance
- [ ] PDF generation and download works
- [ ] Center logo/name included
- [ ] Anonymization option works

### Phase 5: Integration Testing and Polish (Days 9-10)

1. Full flow testing
2. Error handling improvements
3. Loading state improvements
4. UI/UX polish
5. Bug fixes

---

## 8. Verification Checklist

### Authentication
- [ ] Login succeeds with valid credentials
- [ ] Login fails with invalid credentials + error message
- [ ] Logout clears token and redirects to login
- [ ] Protected page access redirects to login
- [ ] Token expiry triggers auto-logout

### Upload
- [ ] PDF drag-and-drop upload
- [ ] PDF click-to-browse upload
- [ ] Text paste upload
- [ ] Loading indicator during upload
- [ ] Navigation to Editor after upload

### Translation
- [ ] Translation completes within 30 seconds
- [ ] Findings grouped by body region
- [ ] Each finding shows urgency level
- [ ] Original medical terms preserved in parentheses

### Editing
- [ ] Patient-friendly text editable
- [ ] Add key point
- [ ] Delete key point
- [ ] Change urgency level
- [ ] Delete finding
- [ ] Restore deleted finding
- [ ] Auto-save works
- [ ] Manual save works

### Preview and Export
- [ ] Preview modal displays
- [ ] Deleted findings excluded from preview
- [ ] PDF download succeeds
- [ ] PDF includes center logo
- [ ] PDF includes center name
- [ ] Anonymization option works
- [ ] Approval status saved

### End-to-End Flow
1. Login as doctor
2. Upload radiology report PDF
3. Review translation results
4. Edit some findings
5. Delete one finding
6. Preview changes
7. Approve and download PDF
8. Open PDF and verify content

---

## 9. Success Metrics

### MVP Stage (End of January)

| Metric | Target | Measurement |
|--------|--------|-------------|
| Translation generation time | Under 30 seconds | Server logs |
| Edit rate | Under 20% | Edit count / total findings |
| System stability | 99% uptime | Monitoring |
| Pilot centers | 1 center | Contract |

### Expansion Stage (March)

| Metric | Target |
|--------|--------|
| Monthly report volume | 100+ |
| Center NPS | 40+ |
| Patient re-inquiry rate reduction | 20%+ |

---

## 10. Open Questions for Implementation

1. **LLM Selection**: OpenAI GPT-4 vs Anthropic Claude - which as default?
2. **Korean PDF Generation**: Korean font embedding approach (system fonts vs embed)
3. **File Storage**: Original and generated PDF storage location (local vs S3)
4. **Session Management**: JWT expiry time and refresh token necessity
5. **Error Recovery**: LLM API failure retry logic

---

## 11. Future Considerations (Phase 2+)

- Patient Portal (patient login)
- Email delivery functionality
- Longitudinal comparison reports
- Center-specific tone/style customization
- Multi-language support
- User management UI (admin)
- Password reset
- Usage analytics dashboard
