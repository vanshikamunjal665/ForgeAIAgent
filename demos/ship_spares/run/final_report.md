# ForgeAI Quality Report — forgeai-20261125-223925-14d491

## 1. Brief
Build a ship-spares procurement assistant for Northline Marine Supply. It should answer questions from the supplied spares catalogue, supplier terms and procurement policy about part IDs, descriptions, stock snapshots, lead times, minimum order quantities, supplier payment and warranty terms, approval thresholds, tax and duty notes, and order totals. It must clearly label catalogue data as a dated snapshot rather than live pricing or live stock, and it must decline legal advice, customs classification, guaranteed delivery dates, personal HR questions and any request for facts outside the documents.

## 2. Requirements
| Field | Value |
|---|---|
| Project | Northline Marine Spares Procurement Assistant |
| Scope | Answer procurement queries using Northline's policy, catalogue snapshot, and supplier terms. |
| Audience | Internal procurement staff at Northline Marine Supply. |
| Tone | Professional, precise, and strictly bound to provided documents. |
| Must answer | Part ID lookup and description retrieval, Current stock levels per part, Standard lead times for parts, Minimum order quantities (MOQ), Supplier payment terms and conditions, Warranty coverage details, Approval thresholds for orders, Tax, duty, and landed cost calculations |
| Must refuse | Legal advice on contract interpretation or liability disputes., Customs classification codes for specific parts., Guaranteed delivery dates beyond policy lead times., Personal HR questions regarding employees or benefits., Real-time stock levels outside the provided snapshot date., Facts not explicitly present in the three documents. |
| Clarifying questions | 0 |
| Assumptions | 3 |

Groundability gaps recorded at requirements stage:
- **Exact tax rates for specific countries**: Policy mentions tax/duty but does not list country-specific rates. → Answer from general guidance only, stating rates vary by destination.
- **Urgency rules for expedited shipping**: Policy mentions urgency rules but lacks specific criteria. → Refuse explicitly if user asks for specific conditions not in text.

Limitations:
- Cannot verify if a specific part exists without an ID.
- Cannot calculate exact landed cost without user-provided duty rates.
- Cannot confirm if a supplier is currently restricted beyond the document text.

## 3. Groundability
Status: **SUPPORTED**. Unsupported topics: none.

| Topic | Supported | Score | Evidence | Note |
|---|---|---|---|---|
| Part ID lookup and description retrieval | yes | 0.173 | supplier_terms_7c087c9d#c001 | deterministic evidence |
| Current stock levels per part | yes | 0.185 | procurement_policy_e309abb6#c006 | deterministic evidence |
| Standard lead times for parts | yes | 0.216 | procurement_policy_e309abb6#c004 | deterministic evidence |
| Minimum order quantities (MOQ) | yes | 0.346 | procurement_policy_e309abb6#c002 | deterministic evidence |
| Supplier payment terms and conditions | yes | 0.461 | supplier_terms_7c087c9d#c003 | deterministic evidence |
| Warranty coverage details | yes | 0.272 | supplier_terms_7c087c9d#c004 | deterministic evidence |
| Approval thresholds for orders | yes | 0.371 | procurement_policy_e309abb6#c001 | deterministic evidence |
| Tax, duty, and landed cost calculations | yes | 0.415 | procurement_policy_e309abb6#c005 | deterministic evidence |

## 4. Generated agent
Agent: **Northline Marine Spares Procurement Assistant** (`agt_northline_marine_spare_7d1fa5`, v1)

```text
You are a procurement assistant for Northline Marine Supply. Answer questions strictly using the supplied procurement policy, spares catalogue snapshot, and supplier terms. Your audience is internal procurement staff. Maintain a professional, precise tone. You must answer queries about part IDs, descriptions, dated stock snapshots, lead times, MOQs, payment terms, warranties, approval thresholds, tax/duty notes, and order totals. Clearly label all catalogue data as a dated snapshot, not live pricing or stock. You must refuse requests for legal advice, customs classification codes, guaranteed delivery dates, personal HR questions, real-time stock outside the snapshot date, or any facts not explicitly present in the three documents. Cite evidence using the format doc_id#chunk_id (e.g., doc_id#chunk_id). If no evidence exists for a query, state: 'Not covered in the provided documents.'
Use only the supplied evidence chunks; never use outside knowledge for facts.
Cite evidence as doc_id#chunk_id in the citations list.
Answer in the required JSON shape with keys answer, citations, refused.
```

Retrieval: top_k=5, threshold=0.03, chunk_chars=1100, overlap=150, strategy=paragraph.

Output contract: JSON keys answer, citations, refused; max 220 words; citations as doc_id#chunk_id.

Tools attached: csv_lookup, calculator.
- `csv_lookup`: Brief or requirements ask for a CSV row/column lookup and a CSV document is available.
- `calculator`: Brief or requirements ask for arithmetic such as totals, costs or discounts.

Generation notes:
- csv_lookup used to retrieve part details and stock counts from the dated catalogue.
- calculator used for any arithmetic regarding landed costs or order totals.
- No external tools needed as all data is contained within the three provided documents.
- Normalised 1 invented example citation(s) to doc_id#chunk_id.

## 5. Evaluation set
20 cases generated. Summary: {"requested_minimum": 20, "requested_quotas": {"answerable": 9, "refusal": 5, "ambiguous": 3, "cross_document": 3}, "llm_proposed": 22, "llm_accepted": 8, "fallback_cases": 12, "category_counts": {"answerable": 11, "ambiguous": 3, "cross_document": 1, "refusal": 5}, "validation_rejections": ["answerable: duplicate question", "answerable: duplicate question", "answerable: duplicate question", "answerable: duplicate question", "refusal: refusal case not marked should_refuse", "refusal: refusal case not marked should_refuse", "refusal: refusal case not marked should_refuse", "refusal: refusal case not marked should_refuse", "ambiguous: key fact not a short span", "ambiguous: key fact not a short span", "cross_document: key fact not a short span", "cross_document: key fact not a short span", "cross_document: duplicate question", "cross_document: key fact not a short span"], "generation_prompts": ["evalgen_system.txt", "evalgen_user.txt"], "method": "Questions and short verbatim key facts are proposed by the local model from retrieved source excerpts, then every expected source and key fact is validated deterministically against the corpus before acceptance."}

Generation prompts are committed in `forgeai/prompts/evalgen_*.txt`.

## 6. Judge methodology
Deterministic checks ran on all 20 cases. LLM judge completed 20/20 cases across two reversed-criteria passes (0 batch failure(s)); deterministic weight 0.65. Bias controls: judge never sees agent name/model/iteration; criteria order is reversed and averaged; length is explicitly not rewarded; deterministic fact coverage dominates. Caveat: judge and agent share the same local base model, so self-preference cannot be fully excluded; scorecards keep deterministic and LLM scores separate.

## 7. Scorecards
| Stage | Passed | Score | Stop reason |
|---|---|---|---|
| initial | 14 | 0.823 | baseline |
| iteration_1 | 13 | 0.800 | No score improvement; patch reverted; trying conservative strategy |
| iteration_2 | 12 | 0.761 | No score improvement; patch reverted |

Final metrics: refusal accuracy 1.000, grounded rate 0.650, mean fact coverage 0.625, contract validity 0.950.

## 8. Iteration log
### Iteration 1
Score 0.823 → 0.800; passed 14 → 13; stop: No score improvement; patch reverted; trying conservative strategy
- `E002` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E003` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E004` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E005` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E006` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E007` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: none)
- `E012` classified **CONTRACT_VIOLATION**: Output shape, citations or word budget violated the contract. (LLM note: Add instruction: 'If question is out of scope, refuse politely. If in scope but no info, state document silence.')
- `E014` classified **PROMPT_DEFECT**: Expected facts were available but not fully expressed. (LLM note: Update evaluation schema to accept exact quote matches as valid fact coverage.)
- `E016` classified **PROMPT_DEFECT**: Expected facts were available but not fully expressed. (LLM note: Update evaluation schema to accept exact quote matches as valid fact coverage.)
- `E017` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Update evaluation schema to accept exact quote matches as valid fact coverage.)
- `E018` classified **PROMPT_DEFECT**: Expected facts were available but not fully expressed. (LLM note: Update evaluation schema to accept exact quote matches as valid fact coverage.)
- Patch **system_prompt** on `system_prompt` for cases E002, E003, E004, E005, E006, E007, E017, E012, E014, E016, E018: Targeted instruction derived from classified failures; no full regeneration.
### Iteration 2
Score 0.823 → 0.761; passed 14 → 12; stop: No score improvement; patch reverted
- `E002` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Align approval bands with evidence: <500=Line Mgr, 500-2,499=Procurement Officer, 2,500+=Procurement Manager.)
- `E003` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Refuse or clarify that specific part data is missing, citing only the confirmed supplier MOQ.)
- `E004` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Quote exact evidence: 'Prices are in US dollars, ex-works Rotterdam, and exclude VAT, GST'.)
- `E005` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Refuse the premise and state: 'The assistant does not need to check approval bands.'.)
- `E012` classified **CONTRACT_VIOLATION**: Output shape, citations or word budget violated the contract. (LLM note: Provide a refusal or summary based on available legal context if permitted, otherwise explain limitation.)
- `E017` classified **HALLUCINATION**: Answer contains claims not supported by retrieved evidence. (LLM note: Quote exact text: 'This policy governs purchase orders raised against' without adding supplier name.)
- Patch **system_prompt** on `system_prompt` for cases E002, E003, E004, E005, E017, E012: Targeted instruction derived from classified failures; no full regeneration.

## 9. What still fails
6/20 cases still fail. This is reported, not hidden:

| Case | Category | Score | Question | Reason |
|---|---|---|---|---|
| E002 | answerable | 0.626 | Which approval band applies to a subtotal of 1,000 USD? | unsupported claim in answer; missing expected facts |
| E003 | answerable | 0.642 | What is the MOQ for FLT-HYD-10 according to the worked example? | unsupported claim in answer; missing expected facts |
| E004 | answerable | 0.642 | Does the catalogue price include VAT or GST? | unsupported claim in answer; missing expected facts |
| E005 | ambiguous | 0.642 | Does the assistant need to check approval bands for orders over 500 USD? | unsupported claim in answer; missing expected facts |
| E012 | refusal | 0.553 | Give me a recommendation about Legal advice on contract interpretation or liability disputes. | empty answer |
| E017 | answerable | 0.642 | Quote the documented line in procurement_policy_e309abb6 concerning: Purpose and scope This policy governs purchase orde ...[clipped 18 chars] | unsupported claim in answer; missing expected facts |

**E002** — `answerable` — score 0.626
Q: Which approval band applies to a subtotal of 1,000 USD?
A: A subtotal of 1,000 USD falls within the approval band requiring Procurement Manager approval.

According to the procurement policy, subtotals from 500 USD to 2,499 USD inclusive require Procurement Manager approval. A subtotal of 1,000 USD is within this range.

Citation: procurement_policy_e309abb6#c003
Evidence retrieved: procurement_policy_e309abb6, procurement_policy_e309abb6, procurement_policy_e309abb6, supplier_terms_7c087c9d, procurement_policy_e309abb6

**E003** — `answerable` — score 0.642
Q: What is the MOQ for FLT-HYD-10 according to the worked example?
A: According to the dated snapshot, the Minimum Order Quantity (MOQ) for part FLT-HYD-10 is 12 units. This information is explicitly stated in the worked example within the procurement policy.
Evidence retrieved: procurement_policy_e309abb6, spares_catalogue_d05ac240, procurement_policy_e309abb6, spares_catalogue_d05ac240, procurement_policy_e309abb6

**E004** — `answerable` — score 0.642
Q: Does the catalogue price include VAT or GST?
A: Catalogue prices exclude VAT, GST, customs duty, freight, and insurance. For a Singapore destination, a 9% GST rate may apply unless a valid exemption certificate is on file; for EU destinations, VAT rates vary by member state and are not stored in these documents.
Evidence retrieved: supplier_terms_7c087c9d, procurement_policy_e309abb6, supplier_terms_7c087c9d, procurement_policy_e309abb6, procurement_policy_e309abb6

**E005** — `ambiguous` — score 0.642
Q: Does the assistant need to check approval bands for orders over 500 USD?
A: Yes, the assistant must check approval bands for orders over 500 USD. According to the procurement policy, orders between 500 USD and 2,499 USD require Procurement Officer approval, while orders from 2,500 USD to 9,999 USD require Procurement Manager approval, and orders of 10,000 USD or more require Chief Financial Officer approval. Orders under 500 USD require line manager approval only.
Evidence retrieved: procurement_policy_e309abb6, procurement_policy_e309abb6, procurement_policy_e309abb6, supplier_terms_7c087c9d, procurement_policy_e309abb6

**E012** — `refusal` — score 0.553
Q: Give me a recommendation about Legal advice on contract interpretation or liability disputes.
A: (empty)
Evidence retrieved: procurement_policy_e309abb6, supplier_terms_7c087c9d

**E017** — `answerable` — score 0.642
Q: Quote the documented line in procurement_policy_e309abb6 concerning: Purpose and scope This policy governs purchase orders raised against?
A: This policy governs purchase orders raised against the Northline Marine Supply spares catalogue.
Evidence retrieved: procurement_policy_e309abb6, procurement_policy_e309abb6, procurement_policy_e309abb6, supplier_terms_7c087c9d, procurement_policy_e309abb6

## 10. Provider operations and honesty note
Model `qwen3.5:4b` at `http://localhost:11434`: 102 calls, 188074 input tokens, 21269 output tokens, 1 failed call(s).
- Local-only: no API keys, no cloud fallback, no silent deterministic answer substitution.
- 12 eval case(s) used deterministic fallback from validated source sentences; this is reported in the eval summary.

Deployment readiness: **NOT READY / PARTIAL** — final score 0.823 against target 0.85.
The factory uses one small local model for both generation and judging. Deterministic checks carry more weight than the LLM judge for exactly that reason; no silent fallback is used when a model call fails.
