export type Health = {
  available: boolean;
  model: string;
  detail: string;
  models: string[];
};

export type ToolSpec = {
  name: string;
  description: string;
  when_to_use: string;
  parameters: Record<string, string>;
};

export type Config = {
  backend: string;
  model: string;
  base_url: string;
  max_iterations: number;
  min_evals: number;
  target_score: number;
  max_questions: number;
  chunk_chars: number;
  chunk_overlap: number;
  top_k: number;
  retrieval_threshold: number;
  judge_weight: number;
  mutable_at_runtime: boolean;
  config_source: string;
  tools: ToolSpec[];
};

export type RunSummary = {
  run_id: string;
  status: string;
  model: string | null;
  score: number | null;
  run_dir: string;
  detail_url?: string;
};

export type Topic = { topic: string; detail?: string; source_hint?: string };
export type Gap = { topic: string; reason: string; severity: string; resolution: string };

export type Requirements = {
  project_name: string;
  scope: string;
  audience: string;
  tone: string;
  must_answer: Topic[];
  must_refuse: string[];
  assumptions: string[];
  clarification_questions: string[];
  limitations: string[];
  gaps: Gap[];
};

export type EvidenceItem = {
  topic: string;
  supported: boolean;
  best_chunk_id: string;
  best_doc_id: string;
  score: number;
  excerpt: string;
  note: string;
};

export type Groundability = {
  status: 'SUPPORTED' | 'PARTIAL' | 'BLOCKED';
  evidence_matrix: EvidenceItem[];
  unsupported_topics: string[];
  notes: string[];
};

export type AgentDefinition = {
  agent_id: string;
  agent_name: string;
  version: string;
  system_prompt: string;
  retrieval_config: {
    top_k: number;
    threshold: number;
    chunk_chars: number;
    overlap: number;
    strategy: string;
  };
  selected_tools: string[];
  tool_reasons: Record<string, string>;
  output_contract: {
    citation_format: string;
    max_words: number;
    refusal_phrase: string;
    required_keys: string[];
    behaviour: string;
  };
  must_answer_topics: string[];
  must_refuse: string[];
  generation_notes: string[];
};

export type EvalCase = {
  case_id: string;
  category: 'answerable' | 'refusal' | 'ambiguous' | 'cross_document';
  question: string;
  expected_sources: string[];
  key_facts: string[];
  should_refuse: boolean;
  rationale: string;
};

export type CaseResult = {
  case_id: string;
  category: string;
  question: string;
  passed: boolean;
  deterministic_score: number;
  llm_score: number | null;
  final_score: number;
  grounded: boolean;
  fact_coverage: number;
  refusal_correct: boolean;
  contract_valid: boolean;
  issues: string[];
  answer: string;
  citations: string[];
  retrieved_sources: string[];
  judge_notes: string;
};

export type Scorecard = {
  stage: string;
  total_cases: number;
  passed_cases: number;
  overall_score: number;
  deterministic_score: number;
  llm_score: number | null;
  metrics: Record<string, number>;
  cases: CaseResult[];
  validation_note: string;
};

export type Change = {
  kind: string;
  target: string;
  before: string;
  after: string;
  why: string;
  addressed_case_ids: string[];
};

export type IterationLog = {
  iteration: number;
  failures: Array<{
    case_id: string;
    category: string;
    evidence: string;
    signals: Record<string, unknown>;
    llm_diagnosis: string;
  }>;
  changes: Change[];
  score_before: number;
  score_after: number;
  passed_before: number;
  passed_after: number;
  stop_reason: string;
  timestamp: string;
};

export type RunDetail = {
  run_id: string;
  run_dir: string;
  status: string;
  error: string;
  brief: string;
  model: string;
  base_url: string;
  created_at: string;
  notes: string[];
  provider_stats: Record<string, unknown>;
  documents: Array<{ doc_id: string; filename: string; kind: string; chars: number; chunk_count: number }>;
  requirements: Requirements;
  groundability: Groundability;
  agent: AgentDefinition;
  tools: { selected: Record<string, string>; justification_rules?: string };
  evals: { cases: EvalCase[]; generation_summary: Record<string, unknown> };
  initial: Scorecard;
  final: Scorecard;
  iterations: IterationLog[];
  report: string;
};

export type ArtifactItem = {
  path: string;
  name: string;
  size: number;
  kind: string;
};

export type ArtifactContent = {
  path: string;
  size: number;
  truncated: boolean;
  content: string;
};

export type ChatResponse = {
  agent_name: string;
  answer: string;
  citations: string[];
  refused: boolean;
  refusal_reason: string;
  tool_used: string;
  tool_results: Record<string, unknown>;
  retrieved_sources: string[];
  evidence_text: string;
  error: string;
};

export type Preview = {
  preview_id: string;
  brief: string;
  project_name: string;
  requirements: Requirements;
  groundability: Groundability;
  documents: Array<{ doc_id: string; filename: string; kind: string; chars: number; chunk_count: number }>;
  questions: string[];
  stats: Record<string, unknown>;
};

export type JobEvent = { stage: string; message: string; percent: number };

export type JobStatus = {
  job_id: string;
  preview_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  events: JobEvent[];
  result: {
    run_id: string;
    run_dir: string;
    agent: string;
    model: string;
    initial_score: number;
    final_score: number;
    iterations: number;
    cases: number;
    report: string;
  } | null;
  error: string;
};
