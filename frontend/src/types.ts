export interface ScenarioRecordPreview {
  payments: Array<{
    id: string;
    status: string;
    amount_paise: number;
    method: string;
    source_mode: string;
  }>;
  orders: Array<{
    id: string;
    status: string;
    amount_paise: number;
    source_mode: string;
  }>;
  webhooks: Array<{
    event_type: string;
    processed: boolean;
    error_message: string | null;
    source_mode: string;
  }>;
  refunds: Array<{
    id: string;
    status: string;
    amount_paise: number;
    source_mode: string;
  }>;
}

export interface ScenarioItem {
  id: string;
  title: string;
  type: string;
  underlying_type: string | null;
  is_preset: boolean;
  is_ai_generated: boolean;
  source_mode: string;
  complaint_text: string;
  customer_name: string;
  customer_tone: string;
  item_name: string;
  amount_paise: number;
  currency: string;
  receipt_url: string | null;
  receipt_style: string;
  expected_diagnosis: string;
  expected_action: string;
  preview_records: ScenarioRecordPreview;
  created_at: string | null;
}

export interface EvidenceItem {
  id: string;
  evidence_type: string;
  source_mode: string;
  verified: boolean;
  summary: string;
  payload: Record<string, unknown>;
  retrieved_at: string | null;
}

export interface TimelineStep {
  id: number;
  step_index: number;
  agent_name: string;
  tool_name: string;
  status: string;
  duration_ms: number;
  input: Record<string, unknown> | null;
  output: Record<string, unknown> | null;
  created_at: string | null;
}

export interface RecommendationItem {
  id: string;
  diagnosis: string;
  diagnosis_summary: string;
  recommended_action: string;
  target_payment_id: string | null;
  target_order_id: string | null;
  refund_amount_paise: number | null;
  currency: string;
  confidence: number;
  cited_evidence_ids: string[];
  cited_policy_ids: string[];
  cited_policies: Array<{ id: string; title: string; summary: string }>;
  missing_fields: string[];
  injection_flagged: boolean;
  validator_passed: boolean;
  validator_errors: string[];
}

export interface ScenarioCheck {
  expected_diagnosis: string;
  expected_action: string;
  actual_diagnosis: string;
  actual_action: string;
  matched: boolean;
}

export interface DecisionAssessmentItem {
  id: string;
  model_name: string;
  mode: string;
  injection_probability: number;
  evidence_support_probability: number;
  calibrated_diagnosis: string;
  calibrated_diagnosis_confidence: number;
  diagnosis_probabilities: Record<string, number>;
  financial_risk_score: number;
  agrees_with_agent: boolean;
  created_at: string | null;
}

export interface InvestigationDetail {
  id: string;
  scenario_id: string | null;
  scenario_title: string | null;
  scenario_type: string | null;
  is_ai_generated: boolean;
  status: string;
  complaint_text: string;
  customer_name: string | null;
  provided_payment_id: string | null;
  provided_order_id: string | null;
  receipt_url: string | null;
  extracted_receipt: Record<string, unknown> | null;
  injection_detected: boolean;
  injection_notes: string | null;
  evidence_hash: string | null;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  customer_message: string | null;
  duration_ms: number | null;
  error_message: string | null;
  created_at: string | null;
  updated_at: string | null;
  evidence: EvidenceItem[];
  timeline: TimelineStep[];
  recommendation: RecommendationItem | null;
  scenario_check: ScenarioCheck | null;
  decision_assessment?: DecisionAssessmentItem | null;
  approvals: Array<{
    id: string;
    decision: string;
    reviewer: string;
    notes: string | null;
    created_at: string | null;
  }>;
  actions: Array<{
    id: string;
    idempotency_key: string;
    action_type: string;
    status: string;
    result: Record<string, unknown>;
    verified: boolean;
    executed_at: string | null;
  }>;
  audit_logs: Array<{
    id: number;
    actor: string;
    event: string;
    details: Record<string, unknown> | null;
    created_at: string | null;
  }>;
}

export interface DashboardData {
  counts: {
    total: number;
    awaiting_approval: number;
    resolved: number;
    escalated: number;
    requires_information: number;
    rejected: number;
    scenarios_total: number;
  };
  investigations: Array<{
    id: string;
    scenario_id: string | null;
    scenario_title: string;
    scenario_type: string | null;
    is_ai_generated: boolean;
    customer_name: string;
    status: string;
    diagnosis: string | null;
    recommended_action: string | null;
    injection_detected: boolean;
    duration_ms: number | null;
    created_at: string | null;
  }>;
  policies_count: number;
}
