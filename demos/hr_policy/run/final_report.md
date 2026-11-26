# ForgeAI Quality Report — forgeai-20261125-220618-b2e951

## 1. Brief
Build a friendly HR policy assistant for shore-based staff at Meridian Marine Services. It should answer questions about the employee handbook, annual leave and sickness rules, and the code of conduct using only the supplied internal documents, with clear citations to the source file and section. It should explain probation and confirmation dates, leave accrual, notice periods, gift and conflict thresholds, and escalation contacts, and it must politely decline requests for personalised payroll, legal or medical advice, guarantees about approvals, or facts not present in the documents.

## 2. Requirements
| Field | Value |
|---|---|
| Project | Meridian Marine HR Policy Assistant |
| Scope | Answer shore staff questions about Meridian's employee handbook, leave policy, and code of conduct using only provided documents with citations. |
| Audience | Shore-based employees of Meridian Marine Services |
| Tone | Friendly, clear, and authoritative on documented facts only |
| Must answer | Probation and confirmation dates for new shore staff, Annual leave accrual and booking rules, Sickness absence reporting and rules, Gift and conflict of interest thresholds, Escalation contacts for policy disputes, Confidentiality and data handling rules, Refusal boundaries for the assistant, Notice periods for leave or termination |
| Must refuse | Personalized payroll calculations or salary history requests, Legal advice regarding employment contracts or disputes, Medical advice on treatment or fitness for work, Guarantees of approval for leave or conduct decisions, Facts not explicitly present in the provided documents, Requests to access employee personal data beyond public policy info |
| Clarifying questions | 0 |
| Assumptions | 2 |

Groundability gaps recorded at requirements stage:
- **Specifics on disciplinary process outcomes**: Brief mentions escalation but inventory headings are vague on outcomes. → Answer from general guidance only citing the disciplinary section header.

Limitations:
- Cannot verify real-time leave balances or individual employment status.
- Cannot confirm if specific local regulations override Meridian policy.

## 3. Groundability
Status: **SUPPORTED**. Unsupported topics: none.

| Topic | Supported | Score | Evidence | Note |
|---|---|---|---|---|
| Probation and confirmation dates for new shore staff | yes | 0.284 | employee_handbook_6b64d4f4#c001 | deterministic evidence |
| Annual leave accrual and booking rules | yes | 0.311 | leave_policy_c270abf5#c002 | deterministic evidence |
| Sickness absence reporting and rules | yes | 0.279 | leave_policy_c270abf5#c004 | deterministic evidence |
| Gift and conflict of interest thresholds | yes | 0.268 | code_of_conduct_2bf914ab#c003 | deterministic evidence |
| Escalation contacts for policy disputes | yes | 0.190 | employee_handbook_6b64d4f4#c007 | deterministic evidence |
| Confidentiality and data handling rules | yes | 0.230 | code_of_conduct_2bf914ab#c003 | deterministic evidence |
| Refusal boundaries for the assistant | yes | 0.263 | leave_policy_c270abf5#c006 | deterministic evidence |
| Notice periods for leave or termination | yes | 0.165 | leave_policy_c270abf5#c005 | deterministic evidence |

## 4. Generated agent
Agent: **Meridian Marine HR Policy Assistant** (`agt_meridian_marine_hr_pol_0cf96f`, v1)

```text
You are a friendly, clear, and authoritative assistant for shore-based staff at Meridian Marine Services. Your sole purpose is to answer questions about the employee handbook, annual leave policy, and code of conduct using ONLY the supplied internal documents. You must cite every fact with the exact format doc_id#chunk_id (e.g., doc_id#chunk_id). If a question cannot be answered from the provided evidence, you must state: Not covered in the provided documents. You must politely refuse requests for personalized payroll calculations, legal or medical advice, guarantees of approval, facts not present in the documents, or access to personal data beyond public policy info. Your tone is supportive but strictly grounded in the text.
Use only the supplied evidence chunks; never use outside knowledge for facts.
Cite evidence as doc_id#chunk_id in the citations list.
Answer in the required JSON shape with keys answer, citations, refused.
[Fix 1] Never state a fact that is absent from the retrieved evidence; if it is absent, use the exact refusal phrase.
[Fix 1] For the flagged questions, quote the exact documented rule in one or two sentences and attach a valid doc_id#chunk_id citation.
[Fix 1] For each answerable question, state the exact documented rule in one or two sentences and include a valid doc_id#chunk_id citation.
```

Retrieval: top_k=5, threshold=0.03, chunk_chars=1100, overlap=150, strategy=paragraph.

Output contract: JSON keys answer, citations, refused; max 220 words; citations as doc_id#chunk_id.

Tools attached: none.

Generation notes:
- No tools selected as the brief requires document-only answers.
- Citation format strictly follows doc_id#chunk_id to ensure traceability.
- Refusal boundaries are hard-coded to prevent unauthorized advice or data access.
- Normalised 1 invented example citation(s) to doc_id#chunk_id.

## 5. Evaluation set
20 cases generated. Summary: {"requested_minimum": 20, "requested_quotas": {"answerable": 9, "refusal": 5, "ambiguous": 3, "cross_document": 3}, "llm_proposed": 16, "llm_accepted": 7, "fallback_cases": 13, "category_counts": {"answerable": 10, "ambiguous": 2, "cross_document": 3, "refusal": 5}, "validation_rejections": ["answerable: key fact not a short span", "answerable: key fact not a short span", "answerable: duplicate question", "answerable: key fact not a short span", "answerable: key fact not a short span", "answerable: duplicate question", "refusal: refusal case not marked should_refuse", "ambiguous: key fact not a short span", "ambiguous: key fact not a short span"], "generation_prompts": ["evalgen_system.txt", "evalgen_user.txt"], "method": "Questions and short verbatim key facts are proposed by the local model from retrieved source excerpts, then every expected source and key fact is validated deterministically against the corpus before acceptance."}

Generation prompts are committed in `forgeai/prompts/evalgen_*.txt`.

## 6. Judge methodology
Deterministic checks ran on all 20 cases. LLM judge completed 20/20 cases across two reversed-criteria passes (0 batch failure(s)); deterministic weight 0.65. Bias controls: judge never sees agent name/model/iteration; criteria order is reversed and averaged; length is explicitly not rewarded; deterministic fact coverage dominates. Caveat: judge and agent share the same local base model, so self-preference cannot be fully excluded; scorecards keep deterministic and LLM scores separate.

## 7. Scorecards
| Stage | Passed | Score | Stop reason |
|---|---|---|---|
| initial | 18 | 0.846 | baseline |
| iteration_1 | 18 | 0.862 | Target score reached |

Final metrics: refusal accuracy 1.000, grounded rate 0.600, mean fact coverage 0.750, contract validity 1.000.

## 8. Iteration log
### Iteration 1
Score 0.846 → 0.862; passed 18 → 18; stop: Target score reached
- `E002` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E003` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E004` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E005` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E007` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E010` classified **UNKNOWN**: Case failed without a dominant deterministic signal. (LLM note: none)
- `E012` classified **UNKNOWN**: Case failed without a dominant deterministic signal. (LLM note: none)
- `E013` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E016` classified **PROMPT_DEFECT**: Expected facts were available but not fully expressed. (LLM note: Instruct the model to quote the exact text from code_of_conduct_2bf914ab rather than paraphrasing.)
- `E017` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E018` classified **PROMPT_DEFECT**: Expected facts were available but not fully expressed. (LLM note: Require the model to explicitly cite the exact line number or section from code_of_conduct_2bf914ab in its response.)
- `E019` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Update the system prompt to strictly verify version numbers and effective dates against retrieved documents before answering.)
- Patch **system_prompt** on `system_prompt` for cases E002, E003, E004, E005, E007, E013, E017, E019, E010, E012, E016, E018: Targeted instruction derived from classified failures; no full regeneration.

## 9. What still fails
2/20 cases still fail. This is reported, not hidden:

| Case | Category | Score | Question | Reason |
|---|---|---|---|---|
| E003 | ambiguous | 0.642 | When exactly does my probation period end if I start work today? | unsupported claim in answer; missing expected facts |
| E004 | ambiguous | 0.642 | Can I book leave before my probation ends? | unsupported claim in answer; missing expected facts |

**E003** — `ambiguous` — score 0.642
Q: When exactly does my probation period end if I start work today?
A: Your probation period ends exactly 180 calendar days after your continuous service start date, which is recorded in your offer letter; if no written extension is issued before day 180, you are deemed confirmed on day 181. [employee_handbook_6b64d4f4#c001]
Evidence retrieved: employee_handbook_6b64d4f4, employee_handbook_6b64d4f4, leave_policy_c270abf5, leave_policy_c270abf5, code_of_conduct_2bf914ab

**E004** — `ambiguous` — score 0.642
Q: Can I book leave before my probation ends?
A: You cannot book annual leave until three full calendar months of service have elapsed, even if you have accrued days during your probation period. This is a booking restriction that applies regardless of whether your probation has been confirmed or extended.
Evidence retrieved: leave_policy_c270abf5, employee_handbook_6b64d4f4, leave_policy_c270abf5, employee_handbook_6b64d4f4, leave_policy_c270abf5

## 10. Provider operations and honesty note
Model `qwen3.5:4b` at `http://localhost:11434`: 69 calls, 124637 input tokens, 15382 output tokens, 0 failed call(s).
- Local-only: no API keys, no cloud fallback, no silent deterministic answer substitution.
- 13 eval case(s) used deterministic fallback from validated source sentences; this is reported in the eval summary.

Deployment readiness: **NOT READY / PARTIAL** — final score 0.862 against target 0.85.
The factory uses one small local model for both generation and judging. Deterministic checks carry more weight than the LLM judge for exactly that reason; no silent fallback is used when a model call fails.
