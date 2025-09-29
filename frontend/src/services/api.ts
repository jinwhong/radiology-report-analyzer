import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL ?? 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: false,
});

export interface PatientInfo {
  name?: string;
  id?: string;
  dob?: string;
  sex?: string;
}

export interface ExamInfo {
  order_number?: string;
  date?: string;
  description?: string;
  referring_physician?: string;
  report_date?: string;
  signed_by?: string;
}

export interface ClinicalInfo {
  history?: string;
  technique?: string;
  comparison?: string;
}

export interface Finding {
  body_part: string;
  sub_region?: string;
  description: string;
  measurements?: string[];
}

export interface ImpressionItem {
  number?: number;
  text: string;
}

export interface Summary {
  total_findings: number;
  regions_examined?: string[];
  total_measurements?: number;
  impression_items?: number;
}

export interface TranslatedFinding {
  original_description: string;
  patient_friendly_description: string;
  key_points: string[];
  confidence?: number;
  provider_used?: string;
}

export interface TranslationResult {
  success: boolean;
  translated_findings: { [key: string]: TranslatedFinding[] };
  error_message?: string;
  provider_used?: string;
  entity_translations?: Record<string, string>;
}

export interface UpdateTranslationsRequest {
  entity_translations: Record<string, string>;
}

export interface UpdateTranslationsResponse {
  success: boolean;
  entities_updated: number;
  entities_created: number;
  total_processed: number;
  errors: string[];
}

export interface TranslatedReport extends RadiologyReport {
  translated_findings?: { [key: string]: TranslatedFinding[] };
  _metadata: RadiologyReport['_metadata'] & {
    translation_applied?: boolean;
    translation_timestamp?: string;
    llm_provider_used?: string;
  };
}

export interface Entity {
  text: string;
  type: 'ImagingTest' | 'ImagingFindings' | 'BodyPart' | 'Direction' | 
        'Disease_Syndrome_Disorder' | 'Procedure' | 'Measurements';
  confidence: number;
  difficulty: number; // 1-10 scale for patient-friendly translation difficulty
}

export interface NERResult {
  source_text: string;
  entities: Entity[];
  total_entities: number;
  entities_by_type: { [key: string]: number };
  processing_time?: number;
  model_used?: string;
}

export interface NERExtractionResponse {
  success: boolean;
  report_id: string;
  extracted_entities: { [bodyPart: string]: NERResult[] };
  total_entities: number;
  entities_by_type: { [key: string]: number };
  processing_time: number;
  error_message?: string;
}

export interface NERStatusResponse {
  configured: boolean;
  llm_available: boolean;
  supported_entity_types: string[];
  service_info: {
    version: string;
    description: string;
  };
}

export interface RadiologyReport {
  patient: PatientInfo;
  exam: ExamInfo;
  clinical_info?: ClinicalInfo;
  clinical?: ClinicalInfo;
  findings: { [key: string]: Finding[] };
  impression?: ImpressionItem[];
  impressions?: ImpressionItem[];
  summary: Summary;
  extracted_entities?: { [bodyPart: string]: NERResult[] };
  _metadata: {
    source_file: string;
    file_path?: string;
    processed_date?: string;
    upload_timestamp?: string;
    report_id?: string;
    original_filename?: string;
    processing_version?: string;
    entities_extracted_at?: string;
  };
}

export interface ReportListItem {
  id: string;
  filename: string;
  patient_name?: string;
  patient_dob?: string;
  patient_gender?: string;
  exam_date?: string;
  upload_timestamp: string;
  total_findings: number;
  has_translation: boolean;
  has_analysis: boolean;
  has_entities: boolean;
}

export interface ReportMetadataResponse extends ReportListItem {
  metadata: Record<string, any>;
}

export interface UploadResponse {
  success: boolean;
  message: string;
  report_id?: string;
  filename?: string;
}

export interface BatchUploadItem {
  filename: string;
  success: boolean;
  report_id?: string;
  message: string;
  error?: string;
}

export interface BatchUploadResponse {
  batch_id: string;
  success: boolean;
  message: string;
  total_files: number;
  success_count: number;
  failure_count: number;
  results: BatchUploadItem[];
}

export const uploadPDF = async (file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

export const uploadPDFBatch = async (files: File[]): Promise<BatchUploadResponse> => {
  if (!files.length) {
    throw new Error('No files provided for upload');
  }

  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });

  const response = await api.post('/upload/batch', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

export const getReports = async (): Promise<ReportListItem[]> => {
  const response = await api.get('/reports');
  return response.data;
};

export const getReport = async (reportId: string): Promise<RadiologyReport> => {
  const response = await api.get(`/reports/${reportId}`);
  return response.data;
};

export const getReportMetadata = async (reportId: string): Promise<ReportMetadataResponse> => {
  const response = await api.get(`/reports/${reportId}/metadata`);
  return response.data;
};

export const deleteReport = async (reportId: string): Promise<{ success: boolean; message: string }> => {
  const response = await api.delete(`/reports/${reportId}`);
  return response.data;
};

export const getReportPdfUrl = (reportId: string): string => {
  return `${API_BASE_URL}/reports/${reportId}/pdf`;
};

export const getTranslationPrompt = async (reportId: string) => {
  const response = await api.get(`/llm/translation-prompt/${reportId}`);
  return response.data;
};

export const getTranslationStatus = async (reportId: string) => {
  const response = await api.get(`/llm/translation-status/${reportId}`);
  return response.data;
};

export const translateReport = async (
  reportId: string, 
  customPrompt?: string, 
  force: boolean = false
): Promise<TranslationResult & { from_cache?: boolean }> => {
  const response = await api.post(`/llm/translate/${reportId}`, {
    custom_prompt: customPrompt,
    force: force
  });
  return response.data;
};

export const updateEntityTranslations = async (
  request: UpdateTranslationsRequest
): Promise<UpdateTranslationsResponse> => {
  const response = await api.post('/llm/update-translations', request);
  return response.data;
};


export const getNERStatus = async (): Promise<NERStatusResponse> => {
  const response = await api.get('/ner/status');
  return response.data;
};

export const extractEntitiesFromReport = async (
  reportId: string,
  useBatchProcessing: boolean = false
): Promise<NERExtractionResponse> => {
  const response = await api.post(`/ner/reports/${reportId}/extract`, {
    include_confidence: true,
    use_batch_processing: useBatchProcessing
  });
  return response.data;
};

export const getReportEntities = async (
  reportId: string
): Promise<{ report_id: string; extracted_entities: { [bodyPart: string]: NERResult[] }; extraction_metadata: any }> => {
  const response = await api.get(`/ner/reports/${reportId}/entities`);
  return response.data;
};

// Database-linked entities (from new database relationship)
export interface LinkedEntityResponse {
  id: string;
  text: string;
  type: string;
  base_difficulty: number;
  occurrence_count: number;
  created_at: string;
  updated_at?: string;
}

export interface ReportLinkedEntitiesResponse {
  success: boolean;
  report_id: string;
  entities: LinkedEntityResponse[];
  total_entities: number;
}

export const getReportLinkedEntities = async (
  reportId: string
): Promise<ReportLinkedEntitiesResponse> => {
  const response = await api.get(`/reports/${reportId}/entities`);
  return response.data;
};

// Entity Management Types
export interface EntityResponse {
  id: string;
  text: string;
  type: string;
  base_difficulty: number;
  occurrence_count: number;
  translation?: string;
  created_at: string;
  updated_at?: string;
}

export interface TranslationResponse {
  id: string;
  entity_id: string;
  translation: string;
  context_notes?: string;
  usage_count: number;
  created_at: string;
  updated_at?: string;
}

export interface EntityWithTranslationsResponse extends EntityResponse {
  translations: TranslationResponse[];
}

export interface EntityListResponse {
  entities: EntityResponse[];
  total_count: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface EntityStatsResponse {
  total_entities: number;
  entities_by_type: { [key: string]: number };
  total_translations: number;
  entities_with_translations: number;
  avg_difficulty: number;
  difficulty_distribution: { [key: string]: number };
  recent_entities_count: number;
  top_entities: EntityResponse[];
}

export interface EntityListRequest {
  page?: number;
  page_size?: number;
  search?: string;
  entity_type?: string;
  min_difficulty?: number;
  max_difficulty?: number;
  min_occurrence?: number;
  sort_by?: string;
  sort_order?: string;
}

export interface TranslationCreateRequest {
  translation: string;
  context_notes?: string;
}

export interface TranslationUpdateRequest {
  translation?: string;
  context_notes?: string;
}

// Entity Management API Functions
export const getEntities = async (params: EntityListRequest = {}): Promise<EntityListResponse> => {
  const response = await api.get('/entities', { params });
  return response.data;
};

export const getEntity = async (entityId: string): Promise<EntityWithTranslationsResponse> => {
  const response = await api.get(`/entities/${entityId}`);
  return response.data;
};

export const getEntityStats = async (): Promise<EntityStatsResponse> => {
  const response = await api.get('/entities/stats');
  return response.data;
};

export const createTranslation = async (
  entityId: string,
  request: TranslationCreateRequest
): Promise<TranslationResponse> => {
  const response = await api.post(`/entities/${entityId}/translations`, request);
  return response.data;
};

export const updateTranslation = async (
  translationId: string,
  request: TranslationUpdateRequest
): Promise<TranslationResponse> => {
  const response = await api.put(`/entities/translations/${translationId}`, request);
  return response.data;
};

export const deleteTranslation = async (translationId: string): Promise<{ success: boolean; message: string }> => {
  const response = await api.delete(`/entities/translations/${translationId}`);
  return response.data;
};

// PDF Export Types and Functions
export interface PDFExportRequest {
  include_original_findings?: boolean;
  include_technical_details?: boolean;
  anonymize_patient_info?: boolean;
  language?: string;
}

export interface PDFExportResponse {
  success: boolean;
  filename: string;
  size_bytes: number;
  report_id: string;
  generation_timestamp: string;
  has_translations: boolean;
  has_enhanced_impressions: boolean;
  error_message?: string;
}

export const exportPatientFriendlyPDF = async (
  reportId: string,
  options: PDFExportRequest = {}
): Promise<void> => {
  const response = await api.post(`/reports/${reportId}/export-pdf`, options, {
    responseType: 'blob',
  });
  
  // Create download link
  const blob = new Blob([response.data], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  
  // Extract filename from headers or use default
  const contentDisposition = response.headers['content-disposition'];
  let filename = 'patient_report.pdf';
  if (contentDisposition) {
    const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
    if (filenameMatch) {
      filename = filenameMatch[1];
    }
  }
  
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(link);
};

export const getPDFExportInfo = async (reportId: string): Promise<PDFExportResponse> => {
  const response = await api.get(`/reports/${reportId}/export-pdf/info`);
  return response.data;
};

export default api;
