export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: "CDSCO_OFFICER" | "SPONSOR" | "INVESTIGATOR" | "ADMIN";
  sponsor_id: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface DocumentStatus {
  id: string;
  submission_id: string;
  doc_type: "NDA" | "CTA" | "SAE" | "PSUR" | "BA_BE" | "AMENDMENT";
  drug_name: string | null;
  status: "PROCESSING" | "READY" | "FLAGGED" | "REVIEWED";
  completeness_score: number | null;
  pii_cleared: boolean;
  version_no: number;
  created_at: string;
  processing_steps: string[];
}

export interface DocumentListResponse {
  documents: DocumentStatus[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentSummary {
  document_id: string;
  summary: string;
  key_findings: string[];
  missing_fields: string[];
  sae_count: number;
}

export interface SAEClassification {
  id: string;
  outcome: string | null;
  causality: string | null;
  meddra_pt: string | null;
  meddra_soc: string | null;
  severity_label: string | null;
  severity_confidence: number | null;
  evidence_spans: string[];
  prr_score: number | null;
  signal_detected: boolean;
}

export interface QueryResponse {
  answer: string;
  sources: QuerySource[];
  confidence: number;
  requires_review: boolean;
}

export interface QuerySource {
  chunk_id: string;
  page_no: number | null;
  section_title: string | null;
  content_snippet: string;
  score: number;
}

export interface CompletenessCheck {
  document_id: string;
  score: number;
  missing: Record<string, unknown>[];
  flagged: Record<string, unknown>[];
  recommendation: string;
  generated_at: string;
}

export interface DiffResponse {
  changed_sections: ChangedSection[];
  critical_changes: boolean;
  summary: string;
  diff_html: string | null;
}

export interface ChangedSection {
  section: string;
  change_type: string;
  significance: string;
}

export interface OfficerSummary {
  pending_review: number;
  incomplete_docs: number;
  sae_signals: number;
  avg_completeness: number;
  flagged_saes: Record<string, unknown>[];
  signal_alerts: Record<string, unknown>[];
  recent_activity: Record<string, unknown>[];
}
