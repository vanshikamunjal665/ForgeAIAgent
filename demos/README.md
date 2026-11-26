# Demo runs

Both demos use **synthetic, fictional documents** synthesized with the prompts committed in `hr_policy/synthesis_prompt.md` and `ship_spares/synthesis_prompt.md`. No confidential or real company data is used.

## 1. HR policy — shore staff assistant

- Brief: `hr_policy/brief.txt`
- Documents: `hr_policy/docs/employee_handbook.md`, `leave_policy.md`, `code_of_conduct.md`
- Why it is hard: three overlapping prose documents, cross-document facts (leave accrual, confirmation dates, gift thresholds), and explicit refusal boundaries (payroll, legal, medical advice).
- Run artifacts: `hr_policy/run/` (requirements, groundability, definition, eval suite, scorecards, iteration logs, final report, LLM call log).
- Console transcript: `hr_policy/run_console.log`

## 2. Ship spares — procurement assistant

- Brief: `ship_spares/brief.txt`
- Documents: `spares_catalogue.csv` (40 rows) plus `supplier_terms.md` and `procurement_policy.md`
- Why it is different: structured CSV lookups, arithmetic totals, supplier/policy prose, explicitly dated stock snapshot versus live pricing, and a tool-selection test (`csv_lookup` + `calculator` yes; `current_date` + `http_get` no).
- Run artifacts: `ship_spares/run/` and console transcript `ship_spares/run_console.log`

## Reproduce

```powershell
python -m forgeai.cli run `
  --brief-file demos\hr_policy\brief.txt `
  --documents (Get-ChildItem demos\hr_policy\docs\*.md).FullName `
  --output demos\hr_policy\run

python -m forgeai.cli run `
  --brief-file demos\ship_spares\brief.txt `
  --documents (Get-ChildItem demos\ship_spares\docs\*).FullName `
  --output demos\ship_spares\run
```

If the output directory already contains a run, ForgeAI writes to a nested `run/<run_id>/` folder instead of overwriting evidence. The committed artifacts in `run/` are the recorded runs; delete that folder first if you want a clean replacement.
