# Reports API 가이드

`/reports` 라우터는 업로드된 방사선 보고서와 LLM으로 생성된 강화 데이터를 조회·내보내기·삭제하는 기능을 제공합니다. 이 문서는 각 엔드포인트의 목적, 요청/응답 구조, 사용 시 주의사항을 정리합니다.

## 공통 정보

- 기본 경로: `/reports`
- 필요 데이터: 보고서 업로드 시 생성된 `report_id`
- 주요 의존성: `ReportService`, `generate_patient_friendly_pdf`

## 엔드포인트 요약

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/reports` | 처리된 보고서 목록 조회 |
| GET | `/reports/{report_id}` | 특정 보고서 원본 데이터 조회 |
| GET | `/reports/{report_id}/metadata` | 특정 보고서 메타데이터 조회 |
| GET | `/reports/{report_id}/pdf` | 업로드한 원본 PDF 파일 다운로드 |
| GET | `/reports/{report_id}/enhanced` | 번역/분석이 포함된 강화 보고서 조회 |
| POST | `/reports/{report_id}/export-pdf` | 환자 친화형 PDF 생성 및 다운로드 |
| GET | `/reports/{report_id}/export-pdf/info` | 환자 친화형 PDF 생성 가능 여부 및 메타 정보 |
| DELETE | `/reports/{report_id}` | 보고서와 관련 파일/데이터 삭제 |
| GET | `/reports/{report_id}/entities` | 보고서와 연결된 엔터티 목록 조회 |

아래 섹션에서 각 엔드포인트를 자세히 설명합니다.

## GET `/reports`

- **설명**: 시스템에 저장된 모든 보고서의 메타 리스트를 반환합니다.
- **응답 모델**: `List[ReportListItem]`

```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "filename": "report_a.pdf",
    "patient_name": "Jane Doe",
    "patient_dob": "1978-06-12",
    "patient_gender": "F",
    "exam_date": "2024-12-01",
    "upload_timestamp": "2024-12-15T10:20:30",
    "total_findings": 4,
    "has_translation": true,
    "has_analysis": true,
    "has_entities": true
  }
]
```

- `patient_dob`: Patient date of birth extracted during ingestion.
- `patient_gender`: Patient gender or sex as available in the source data.

## GET `/reports/{report_id}`

- **설명**: 업로드 후 파싱된 원본 보고서 JSON을 반환합니다.
- **응답**: 전체 보고서 딕셔너리
- **에러**: 보고서가 없으면 404 (`FileNotFoundError`)

## GET `/reports/{report_id}/metadata`

- **설명**: 특정 보고서의 메타데이터를 조회합니다. `GET /reports`의 단일 항목과 유사하지만, 원본 파일의 전체 메타데이터를 포함하는 `metadata` 필드가 추가됩니다.
- **응답 모델**: `ReportMetadataResponse`
- **에러**: 보고서가 없으면 404 (`FileNotFoundError`)

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "filename": "report_a.pdf",
  "patient_name": "Jane Doe",
  "patient_dob": "1978-06-12",
  "patient_gender": "F",
  "exam_date": "2024-12-01",
  "upload_timestamp": "2024-12-15T10:20:30",
  "total_findings": 4,
  "has_translation": true,
  "has_analysis": true,
  "has_entities": true,
  "metadata": {
    "report_id": "123e4567-e89b-12d3-a456-426614174000",
    "upload_timestamp": "2024-12-15T10:20:30.000Z",
    "original_filename": "report_a.pdf",
    "source_file": "/path/to/uploads/123e4567-e89b-12d3-a456-426614174000.pdf",
    "processing_version": "1.0"
  }
}
```

## GET `/reports/{report_id}/pdf`

- **설명**: 업로드한 원본 PDF 파일을 다운로드합니다.
- **응답**: `FileResponse` (`application/pdf`), Content-Disposition은 `inline`.
- **주의**: 파일이 없으면 404. 파일명은 `_metadata.original_filename`을 재사용합니다.

```bash
curl -OJ http://localhost:8000/reports/123e4567/pdf
```

## GET `/reports/{report_id}/enhanced`

- **설명**: 번역과 인상 분석이 저장된 강화 보고서를 조회합니다. 데이터가 없으면 원본 보고서를 돌려주며, `enhancement_summary`로 상태를 알려줍니다.

```json
{
  "success": true,
  "enhanced_report": {
    "translated_findings": { ... },
    "enhanced_impressions": [ ... ],
    "_metadata": { ... }
  },
  "enhancement_summary": {
    "has_translation": true,
    "has_analysis": true,
    "message": "Enhanced report with LLM analysis"
  }
}
```

## POST `/reports/{report_id}/export-pdf`

- **설명**: 번역/분석을 포함한 환자 친화형 PDF를 생성해 바로 다운로드합니다.
- **요청 본문**: `PDFExportRequest`

```json
{
  "anonymize_patient_info": false,
  "include_original_findings": false
}
```

- **응답**: PDF 바이너리 (`application/pdf`, Content-Disposition: attachment)
- **주의**: 번역/분석 데이터가 없으면 원본 보고서로 대체합니다. 생성 실패 시 500.

## GET `/reports/{report_id}/export-pdf/info`

- **설명**: 환자 친화형 PDF 생성이 가능한지, 예상 파일명, 번역/분석 여부를 반환합니다.
- **응답 모델**: `PDFExportResponse`

```json
{
  "success": true,
  "filename": "patient_report_jane_doe_2024-12-01.pdf",
  "size_bytes": 0,
  "report_id": "123e4567-e89b-12d3-a456-426614174000",
  "generation_timestamp": "2025-02-18T12:40:00.000000",
  "has_translations": true,
  "has_enhanced_impressions": true
}
```

> `size_bytes`는 사전 계산하지 않으므로 0이 반환됩니다.

## DELETE `/reports/{report_id}`

- **설명**: 보고서 JSON, 원본 PDF, DB 레코드 등을 제거합니다.

```json
{
  "success": true,
  "message": "Report 123e4567-e89b-12d3-a456-426614174000 deleted successfully"
}
```

- **주의**: 삭제 후 복구 불가. 존재하지 않으면 404.

## GET `/reports/{report_id}/entities`

- **설명**: 보고서와 연결된 엔터티 목록을 반환합니다 (DB 구성 시).
- **응답**:

```json
{
  "success": true,
  "report_id": "123e4567-e89b-12d3-a456-426614174000",
  "entities": [
    {
      "id": "abc123",
      "text": "pulmonary nodule",
      "type": "finding",
      "base_difficulty": 7,
      "occurrence_count": 2,
      "created_at": "2025-02-10T09:00:00",
      "updated_at": null
    }
  ],
  "total_entities": 1
}
```

- **주의**: 데이터베이스가 구성되어 있지 않으면 500이 발생할 수 있습니다.

## 활용 팁

- **번역 PDF 다운로드**: 먼저 `POST /llm/translate` 또는 `POST /llm/enhance`로 강화 데이터를 저장한 후 `POST /reports/{report_id}/export-pdf`를 호출하세요.
- **파일 정리**: 장기 보관이 필요 없는 보고서는 `DELETE /reports/{report_id}`로 정리해 저장 공간을 절약합니다.
- **목록 캐싱**: `GET /reports` 응답이 클 수 있으니, UI에서는 페이지네이션 또는 캐싱 전략을 고려하세요.

이 가이드를 사용해 `/reports` 관련 기능을 다른 시스템에서 손쉽게 재사용할 수 있습니다.
