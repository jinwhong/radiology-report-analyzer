# LLM 번역 API 통합 가이드

이 문서는 백엔드의 `/llm` 네임스페이스와 `/upload` 네임스페이스를 활용해 방사선 판독 보고서를 업로드하고 번역·분석하는 방법을 한글로 정리한 자료입니다. 다른 백엔드나 자동화 스크립트에서 이 기능을 재사용하려는 팀을 대상으로 합니다.

## 서비스 개요

- **기능 목적**: 방사선 보고서의 `findings`를 환자 친화적 문장으로 번역하고, `impressions`를 분석해 추적 필요성·긴급도를 평가합니다.
- **주요 구성요소**:
  - FastAPI 애플리케이션 (`backend/app/main.py`)에 등록된 `/upload`, `/llm` 라우터
  - 보고서 저장/조회 로직을 담당하는 `ReportService` (`backend/services/report_service.py`)
  - LLM 기반 번역을 수행하는 `DatabaseEnhancedTranslationService` (`backend/services/llm/enhanced_translation.py`)
  - 번역 작업을 직렬화하는 `TranslationQueue` (`backend/services/llm/translation_queue.py`)
- **저장소**: 데이터베이스가 설정되어 있으면 DB를 사용하고, 그렇지 않으면 JSON 백업 파일을 사용합니다.
- **관측성**: Langfuse를 활성화하면 스팬이 생성되며, 큐 메트릭으로 작업 상태를 추적할 수 있습니다.

## 기본 URL과 환경 변수

| 항목 | 값 |
| --- | --- |
| 기본 베이스 경로 | `http(s)://<backend-host>:<port>` |
| 번역 API 프리픽스 | `/llm` |
| 업로드 API 프리픽스 | `/upload` |
| 기본 포트 | 8000 (`BACKEND_PORT`로 변경 가능, `backend/run.py`) |
| 허용 확장자 | `.pdf` (`settings.allowed_extensions`, `backend/app/config.py:48`) |
| 단일 파일 최대 크기 | 10 MB (`settings.max_upload_size`, `backend/app/config.py:47`) |
| 배치 업로드 최대 파일 수 | 1000 (`settings.upload_batch_max_files`, `backend/app/config.py:49`) |
| 배치 업로드 동시성 | 30 (`settings.upload_batch_concurrency`, `backend/app/config.py:50`) |
| 번역 큐 워커 수 | 2 (`settings.translation_queue_workers`, `backend/app/config.py:62`) |

서비스에는 별도의 인증이 없으므로 역프록시, 네트워크 ACL, VPN 등을 사용해 접근을 통제해야 합니다.

## 전제 조건

1. PDF를 업로드해 `report_id`를 확보합니다. 업로드는 `/upload` 엔드포인트를 통해 이루어지며, 후속 번역·분석은 이 `report_id`를 기준으로 수행됩니다.
2. LLM 제공자 설정이 유효한지 `GET /llm/status`로 확인합니다. `configured`가 `false`면 번역 호출이 실패합니다.
3. `.env`에 LLM 키, Langfuse 키, 배치 업로드/번역 관련 설정이 올바르게 지정되어 있어야 합니다.

## 대표 시나리오 워크플로

1. 여러 PDF를 한꺼번에 업로드 : `POST /upload/batch`
2. 업로드 응답의 `results` 배열에서 성공한 항목의 `report_id` 수집
3. 이미 번역됐는지 `GET /llm/translation-status/{report_id}`로 확인
4. 미번역 보고서는 `POST /llm/translate/{report_id}` (또는 `POST /llm/enhance/{report_id}`) 호출
5. 필요 시 `entity_translations`를 자체 용어집에 저장하거나, `POST /llm/update-translations`로 보정값을 반영

아래 섹션에서는 엔드포인트별 세부 사항과 요청/응답 예시를 제공합니다.

## 업로드 API

### `POST /upload`

- **파일**: `multipart/form-data`, 필드 이름 `file`
- **설명**: 단일 PDF를 업로드하고 즉시 파싱합니다 (`backend/api/routers/upload.py:44`).
- **응답 모델**: `UploadResponse` (`backend/api/schemas/upload.py:6`)

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@report_a.pdf"
```

```json
{
  "success": true,
  "message": "PDF processed successfully",
  "report_id": "123e4567-e89b-12d3-a456-426614174000",
  "filename": "report_a.pdf"
}
```

응답은 업로드 성공 여부(`success`), 저장된 보고서 ID(`report_id`), 원본 파일명(`filename`)을 포함합니다.

### `POST /upload/batch`

- **파일**: `multipart/form-data`, 필드 이름 `files`를 여러 번 반복
- **설명**: 동시에 여러 PDF를 업로드합니다 (`backend/api/routers/upload.py:74`).
- **검증**:
  - 첨부된 파일이 없으면 400 (InvalidFileFormatError)
  - 파일 수가 `upload_batch_max_files` 초과 시 400
  - 업로드 중 파일 크기가 `max_upload_size`를 넘으면 해당 파일만 실패 처리 후 삭제
- **응답 모델**: `BatchUploadResponse` (`backend/api/schemas/upload.py:38`)

```bash
curl -X POST http://localhost:8000/upload/batch \
  -F "files=@report_a.pdf" \
  -F "files=@report_b.pdf"
```

```json
{
  "batch_id": "df9d6e9a-1234-4fe3-85df-abcdef123456",
  "success": true,
  "message": "Processed 2 of 2 files successfully",
  "total_files": 2,
  "success_count": 2,
  "failure_count": 0,
  "results": [
    {
      "filename": "report_a.pdf",
      "success": true,
      "report_id": "123e4567-e89b-12d3-a456-426614174000",
      "message": "PDF processed successfully",
      "error": null
    },
    {
      "filename": "report_b.pdf",
      "success": true,
      "report_id": "223e4567-e89b-12d3-a456-426614174000",
      "message": "PDF processed successfully",
      "error": null
    }
  ]
}
```

`results` 배열에서 파일별 성공 여부와 `report_id`를 확인하고, `failure_count`가 0이 아닐 경우 실패 사유(`error`)를 참고합니다.

### 업로드 후 처리

- 각 파일은 업로드 디렉터리에 저장된 뒤 `ReportService.process_pdf`로 파싱됩니다.
- 파싱이 끝나면 보고서 데이터와 메타데이터가 DB 또는 JSON 파일에 저장됩니다.
- 업로드 단계에서 오류가 발생하면 파일은 자동으로 삭제되며, 결과는 `BatchUploadItem.error`에 문자열로 표시됩니다.

## 번역 및 분석 API (`/llm`)

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/llm/status` | LLM 구성 여부와 공급자 정상 상태 확인 |
| POST | `/llm/translate/{report_id}` | `findings`를 환자 친화적 문장으로 번역 |
| POST | `/llm/analyze/{report_id}` | `impressions`를 분석해 추적 필요성/긴급도 판단 |
| POST | `/llm/enhance/{report_id}` | 번역과 인상 분석을 한 번에 수행 |
| GET | `/llm/translation-status/{report_id}` | 번역 완료 여부, 캐시 정보 조회 |
| GET | `/llm/translation-prompt/{report_id}` | 번역 시 사용한 프롬프트 템플릿 확인 (디버깅) |
| POST | `/llm/update-translations` | 엔터티 번역 사전 일괄 업데이트 |

### `GET /llm/status`

- **파일 참조**: `backend/api/routers/llm.py:57`
- **응답 모델**: `LLMStatusResponse` (`backend/api/schemas/llm.py:138`)

```json
{
  "configured": true,
  "available_providers": ["openai"],
  "service_status": {
    "openai": true,
    "anthropic": false
  }
}
```

LLM 설정이 정상인지(`configured`), 어떤 공급자가 사용 가능한지(`available_providers`), 각 공급자의 헬스 상태(`service_status`)를 반환합니다.

### `POST /llm/translate/{report_id}`

- **파일 참조**: `backend/api/routers/llm.py:81`
- **입력**:
  - 경로 변수 `report_id`
  - 선택적 JSON 본문 `TranslationRequest` (`backend/api/schemas/llm.py:16`)
    - `difficulty_threshold` (1~10): 어려운 의료 용어만 번역하도록 필터링, 미지정 시 `settings.entity_difficulty_threshold`(기본 6)
- **호출 흐름**:
  1. 보고서가 존재하는지 확인 (`ReportService.get_report`)
  2. 이미 번역이 저장돼 있으면 캐시값을 반환하고 종료 (`from_cache=true`)
  3. 번역이 필요하면 Langfuse 스팬과 함께 큐에 작업 등록 → LLM 호출 → 결과 저장 (`backend/services/llm/enhanced_translation.py`)
  4. 번역 결과, 엔터티 번역 사전, 난이도 임계값 등 메타데이터를 응답
- **응답 모델**: `TranslationResponse` (`backend/api/schemas/llm.py:33`)

```bash
curl -X POST http://localhost:8000/llm/translate/123e4567 \
  -H "Content-Type: application/json" \
  -d '{"difficulty_threshold": 7}'
```

```json
{
  "success": true,
  "translated_findings": {
    "brain": [
      {
        "original_description": "No acute intracranial abnormality",
        "patient_friendly_description": "뇌 스캔에서 급성 이상이 보이지 않습니다",
        "key_points": ["뇌출혈 징후 없음", "종양 소견 없음"],
        "severity_explanation": null,
        "confidence": 0.95,
        "provider_used": "openai"
      }
    ]
  },
  "provider_used": "openai",
  "from_cache": false,
  "translation_metadata": {
    "cached": false,
    "timestamp": "2025-02-18T12:34:56.123456"
  },
  "entity_translations": {
    "intracranial abnormality": "두개강 안의 이상"
  },
  "difficulty_threshold_used": 7
}
```

성공 시 번역된 영역별 `translated_findings`, 사용한 공급자(`provider_used`), 캐시 여부(`from_cache`), 엔터티 번역 사전(`entity_translations`)이 포함됩니다.

### `POST /llm/analyze/{report_id}`

- **파일 참조**: `backend/api/routers/llm.py:226`
- **설명**: `impressions` 배열을 분석해 권장 추적 조치, 긴급도, 주요 발견사항을 생성합니다.
- **응답 모델**: `ImpressionAnalysisResponse` (`backend/api/schemas/llm.py:80`)

```json
{
  "success": true,
  "enhanced_impressions": [
    {
      "original_text": "Small pulmonary nodule",
      "enhanced_text": "작은 폐 결절이 발견되었습니다",
      "requires_follow_up": true,
      "urgency_level": "medium",
      "follow_up_timeframe": "3-6 months",
      "follow_up_type": "CT scan",
      "key_findings": ["4mm nodule in right upper lobe"],
      "recommendations": ["Follow-up CT in 3-6 months"]
    }
  ],
  "analysis_summary": {
    "total_impressions": 1,
    "follow_up_required": 1,
    "critical_findings": 0
  },
  "provider_used": "openai",
  "from_cache": false
}
```

분석 결과(`enhanced_impressions`)와 요약 통계(`analysis_summary`)가 제공되며, 이미 저장된 분석이 있다면 `from_cache`가 `true`입니다.

### `POST /llm/enhance/{report_id}`

- **파일 참조**: `backend/api/routers/llm.py:312`
- **설명**: 번역과 인상 분석을 하나의 요청으로 처리합니다. 이미 두 결과가 모두 있을 경우 캐시 데이터를 반환합니다.
- **입력 본문**: `TranslationRequest`와 동일
- **응답 모델**: `EnhancementResponse` (`backend/api/schemas/llm.py:113`)

```json
{
  "success": true,
  "report_id": "123e4567-e89b-12d3-a456-426614174000",
  "enhanced_report": {
    "translated_findings": { ... },
    "enhanced_impressions": [ ... ],
    "_metadata": {
      "translation_timestamp": "2025-02-18T12:34:56.123456",
      "analysis_timestamp": "2025-02-18T12:35:10.000000",
      "llm_provider": "openai",
      "difficulty_threshold": 6
    }
  },
  "enhancement_summary": {
    "translation_added": true,
    "impression_analysis_added": true,
    "critical_findings": 0
  },
  "llm_provider_used": "openai",
  "from_cache": false
}
```

전체 보고서 스냅샷(`enhanced_report`)과 요약(`enhancement_summary`)을 한 번에 반환합니다.

### `GET /llm/translation-status/{report_id}`

- **파일 참조**: `backend/api/routers/llm.py:388`
- **응답 모델**: `TranslationStatusResponse` (`backend/api/schemas/llm.py:171`)

```json
{
  "has_translation": true,
  "translated_findings": { "brain": [ ... ] },
  "translation_timestamp": "2025-02-18T12:34:56.123456",
  "provider_used": "openai"
}
```

번역 존재 여부(`has_translation`), 저장된 번역, 타임스탬프, 공급자를 확인할 수 있습니다.

### `GET /llm/translation-prompt/{report_id}`

- **파일 참조**: `backend/api/routers/llm.py:356`
- **응답 모델**: `TranslationPromptResponse` (`backend/api/schemas/llm.py:156`)

```json
{
  "prompt_version": "1.0",
  "single_prompt": "Translate this medical finding...",
  "batch_prompt": "Translate these medical findings..."
}
```

개발·디버깅을 위해 현재 사용 중인 단일/배치 프롬프트를 확인할 수 있습니다.

### `POST /llm/update-translations`

- **파일 참조**: `backend/api/routers/llm.py:414`
- **설명**: 엔터티 번역 사전(의학 용어 ↔ 환자 친화적 표현)을 일괄 갱신합니다.
- **입력 본문**: `UpdateTranslationsRequest` (`backend/api/schemas/llm.py:183`)

```json
{
  "entity_translations": {
    "hepatic cyst": "간에 생긴 액체 주머니",
    "periventricular white matter": "뇌실 주변의 백질"
  }
}
```

- **응답 모델**: `UpdateTranslationsResponse` (`backend/api/schemas/llm.py:202`)

```json
{
  "success": true,
  "entities_updated": 2,
  "entities_created": 0,
  "total_processed": 2,
  "errors": []
}
```

성공 여부와 갱신·생성된 엔터티 수, 실패 목록(`errors`)을 제공합니다.

## 다량 번역 자동화 예시

배치 업로드 응답에서 얻은 `report_id` 리스트를 순회하면서 번역하는 스크립트 예시는 다음과 같습니다.

```python
import requests

BASE_URL = "http://localhost:8000"
report_ids = ["123e4567-e89b-12d3-a456-426614174000", "223e4567-e89b-12d3-a456-426614174000"]

for report_id in report_ids:
    status = requests.get(f"{BASE_URL}/llm/translation-status/{report_id}").json()
    if status.get("has_translation"):
        print(report_id, "이미 번역 완료")
        continue

    resp = requests.post(
        f"{BASE_URL}/llm/translate/{report_id}",
        json={"difficulty_threshold": 6}
    )
    resp.raise_for_status()
    data = resp.json()
    print(report_id, "번역 성공", data.get("provider_used"))
```

## 오류 처리 및 예외

- `report_id`가 존재하지 않을 때: `FileNotFoundError` → HTTP 404
- 번역 중 예외(LLM 타임아웃 등): `LLMServiceError` → HTTP 503, `detail`에 오류 메시지 포함
- 본문 검증 실패: FastAPI 기본 422 응답
- 업로드 시 확장자/크기 오류: `InvalidFileFormatError` → HTTP 400

응답 형태는 모두 `{ "detail": "메시지" }` 패턴을 따릅니다.

## 운영 고려 사항

- **큐 병렬 처리**: 번역 요청은 `TranslationQueue`를 통해 직렬화되므로 대량 요청 시 큐 대기 시간이 발생할 수 있습니다. 처리량이 필요하면 `translation_queue_workers` 값을 늘리고 인프라 리소스를 조정하십시오.
- **캐싱 전략**: 번역과 엔터티 사전은 DB 및 메모리 캐시에 저장됩니다. 응답의 `from_cache` 플래그와 `translation_metadata.timestamp`를 사용해 재사용 여부를 판단할 수 있습니다.
- **난이도 임계값**: 의료 용어 번역 범위를 제어하는 핵심 파라미터입니다. 기본값(6)은 중간 난이도 이상 용어만 번역합니다.
- **Langfuse**: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`가 설정돼 있으면 자동으로 스팬이 기록됩니다. 설정이 없으면 로그에 경고가 남고 비활성화됩니다.
- **에러 모니터링**: 503 또는 400 응답이 늘어나면 LLM 공급자 상태, 업로드된 PDF 품질, 설정 값을 점검하십시오.

## 참고 소스 코드

- 업로드 라우터: `backend/api/routers/upload.py`
- 번역/분석 라우터: `backend/api/routers/llm.py`
- Pydantic 스키마: `backend/api/schemas/upload.py`, `backend/api/schemas/llm.py`
- 번역 서비스 구현: `backend/services/llm/enhanced_translation.py`
- 번역 큐: `backend/services/llm/translation_queue.py`
- 설정: `backend/app/config.py`

이 문서를 기반으로 다른 백엔드에서도 업로드와 번역 기능을 쉽게 연동할 수 있으며, 환경에 맞춰 설정 값을 조정하면 효율적으로 대규모 보고서를 처리할 수 있습니다.
