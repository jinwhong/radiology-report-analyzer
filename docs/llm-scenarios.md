# LLM 번역/업로드 활용 시나리오

이 문서는 `/upload`와 `/llm` API를 연계해 실제 업무 플로우를 구성할 때 참고할 수 있는 대표 시나리오를 정리한 것입니다. 각 단계에서 호출할 엔드포인트와 주의사항을 함께 안내합니다.

## 시나리오 1. 대량 PDF 업로드 후 일괄 번역

1. **여러 PDF 업로드** – `POST /upload/batch`
   - `files` 필드에 다중 파일을 첨부합니다.
   - 응답의 `results` 배열에서 `success=true` 항목의 `report_id`만 추려서 다음 단계에 사용합니다.
2. **기존 번역 여부 확인** – `GET /llm/translation-status/{report_id}`
   - `has_translation`이 `true`이면 저장된 번역을 바로 재사용합니다.
   - `from_cache` 개념이 있으므로, 이후 엔드포인트 호출 시 중복 번역을 피할 수 있습니다.
3. **번역 실행** – `POST /llm/translate/{report_id}`
   - 번역이 필요한 보고서만 호출합니다.
   - `difficulty_threshold`를 통해 번역 난이도 필터링을 조정하세요 (기본 6).
4. **결과 저장/배포**
   - 응답의 `translated_findings`/`entity_translations`를 DB나 프론트엔드에 반영합니다.
   - 실패 시 503이 반환되므로 재시도 로직을 두거나 큐 상태를 확인합니다.

### 자동화 코드 샘플

```python
import requests

base = "http://localhost:8000"
files = [("files", open("report_a.pdf", "rb")), ("files", open("report_b.pdf", "rb"))]

batch_resp = requests.post(f"{base}/upload/batch", files=files).json()
report_ids = [item["report_id"] for item in batch_resp["results"] if item["success"]]

for rid in report_ids:
    status = requests.get(f"{base}/llm/translation-status/{rid}").json()
    if status.get("has_translation"):
        continue
    translate = requests.post(f"{base}/llm/translate/{rid}", json={"difficulty_threshold": 6})
    translate.raise_for_status()
```

## 시나리오 2. 단일 보고서 빠른 번역/분석 실행

1. **업로드** – `POST /upload`
2. **번역과 인상 분석을 한 번에** – `POST /llm/enhance/{report_id}`
   - 번역과 `impressions` 분석이 동시에 필요할 때 사용합니다.
   - 응답의 `enhanced_report`에 번역 결과·인상 분석 결과가 모두 포함됩니다.
3. **UI 갱신** – 프론트엔드에서 `enhancement_summary`를 이용해 Critical finding 여부 등 주요 포인트를 표시합니다.

## 시나리오 3. 사전 보정 후 재번역

1. **엔터티 번역 사전 갱신** – `POST /llm/update-translations`
   - 기존 결과에서 어색한 표현을 발견하면 이 엔드포인트를 사용해 수정합니다.
2. **기존 번역 삭제 또는 덮어쓰기**
   - 보고서를 재번역하려면 앱 로직으로 기존 번역을 제거하거나 덮어쓰게 설계해야 합니다 (현재 API는 삭제 엔드포인트를 제공하지 않으므로 `ReportService` 활용 또는 DB 레벨에서 처리).
3. **재번역 실행** – `POST /llm/translate/{report_id}`
   - 업데이트된 사전이 적용된 번역 결과를 획득합니다.

## 시나리오 4. 번역 상태 모니터링 및 장애 대응

1. **서비스 상태 체크** – `GET /llm/status`
   - 배치 작업 전후로 호출해 `configured`와 각 공급자의 `service_status`를 확인합니다.
2. **번역 큐 모니터링**
   - 현재 API에는 큐 상태 조회 엔드포인트가 없으므로, 로그 또는 내부 모니터링 시스템을 통해 워커 상태를 추적합니다.
   - 큐 처리 지연이 늘어나면 `translation_queue_workers` 값을 조정하거나 LLM 호출 한도를 확인합니다.
3. **실패 로그 처리**
   - 503 (`LLMServiceError`) 발생 시 재시도 전략을 적용합니다.
   - 400 (`InvalidFileFormatError`)은 업로드 단계에서 파일 확장자/크기를 검증하도록 사전에 방지합니다.

## 시나리오 5. 디버깅/QA용 프롬프트 확인

1. **프롬프트 조회** – `GET /llm/translation-prompt/{report_id}`
   - 번역 품질 이슈를 재현할 때 현재 적용된 단일/배치 프롬프트를 확인합니다.
2. **Context 확인**
   - 필요 시 `DatabaseEnhancedTranslationService`의 로그를 통해 어떤 컨텍스트가 LLM에 전달됐는지 살펴봅니다.

## 공통 팁

- 모든 LLM 엔드포인트는 작업 완료 후 응답을 반환합니다. 즉, `POST /llm/translate`와 `POST /llm/enhance`는 번역/분석이 끝난 뒤 JSON 결과를 돌려줍니다.
- 응답의 `from_cache`가 `true`일 경우, 이전에 저장된 결과를 재사용한 것입니다. 재번역이 필요하다면 기존 데이터를 삭제하거나 별도 처리 로직을 마련하세요.
- 장기적으로는 업로드 결과, 번역 요청/응답을 중앙 로그나 메트릭 시스템(Grafana, Langfuse 등)에 기록해 추세를 파악하세요.

이 시나리오 문서를 통해 팀 내부에서 목적에 맞는 API 호출 순서를 쉽게 정리하고 자동화할 수 있습니다.
