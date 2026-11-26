# Synthesis prompt (HR policy demo)

The three documents in `docs/` were generated with the exact prompt below. All company names, people, offices, dates, contacts and figures are synthetic, fictional data created for a demo. No real employee records or real company policy were used.

## Exact prompt

```text
You are writing source documents for a retrieval-augmented HR policy assistant demo.
Create three Markdown files: employee_handbook.md, leave_policy.md and code_of_conduct.md.
Use only fictional company Meridian Marine Services. Use plain ASCII.

Requirements:
- Each document must be 700-1200 words and begin with a single "#" title. Use "##" section headings.
- Cover shore staff at four named offices: Portsmouth headquarters, Rotterdam service office, Singapore regional office, Houston customer desk.
- Keep all facts mutually consistent across documents. Effective dates: handbook v3.2 and leave policy v2.4 and code v4.0 all effective 1 March 2025; prior versions effective 1 June 2024.
- Use these exact numbers everywhere they appear: leave year 1 January to 31 December; 25 working days annual leave; 8 office public holidays; monthly accrual 2.083 days (25/12); accrual starts on continuous service start date including probation; first partial month counts if start date is on or before the 15th; leave cannot be taken until 3 full calendar months of service; probation 180 calendar days / 6 months; deemed confirmation on day 181 if no written extension; extension must be written before day 180; carry-over max 5 days expiring 31 March; booking notice 10 working days; manager response 5 working days; sickness reporting by 09:30 or within 2 hours; self-certification 7 calendar days; certificate from day 8; 3 unpaid waiting days then 20 paid days in rolling 12 months; compassionate 5 working days; paternity 10 working days within 26 weeks; maternity 26 + 26 weeks; personal leave 20 working days after 12 months; working week 37.5 hours; overtime approved in advance and repaid time-in-lieu within 30 days; payroll cut-off 25th paid last working day; gift/hospitality threshold 50 USD; disclosure within 5 working days; incident report 24 hours; first warning 12 months; final warning 18 months; suspension review every 5 working days.
- Include one apparent ambiguity that is answerable from the text: "probation" versus "confirmation" dates and calendar-year versus anniversary-year leave.
- Include overlap facts in at least two documents: the 25-day/2.083 accrual rule and the probation/confirmation rule.
- Include named escalation contacts: people@meridianmarine.example, payroll@meridianmarine.example, Aisha Khan (Portsmouth and Houston), Bas de Vries (Rotterdam), Mei Lin (Singapore), and the HR Hub.
- Include explicit refusal boundaries: no personalised payroll, tax, legal or medical advice; no guarantees of approval; no facts outside the documents; direct unanswered questions to People Operations.
- Do not include real people, real companies, real contact details or real policy text.
- Write in a neutral internal-policy tone, with concrete numbers in every section where relevant.

Output only the three documents with their full content.
```
