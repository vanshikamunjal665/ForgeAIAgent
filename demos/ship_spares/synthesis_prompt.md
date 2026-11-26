# Synthesis prompt (ship spares demo)

The documents in `docs/` were generated with the exact prompt below. Northline Marine Supply, all suppliers, part IDs, prices, stock counts, contacts and dates are synthetic, fictional data created for a demo. No real catalogue, contract or supplier information was used.

## Exact prompt

```text
You are writing source documents for a retrieval-augmented ship-spares procurement assistant demo.
Create three files in docs/: spares_catalogue.csv, supplier_terms.md and procurement_policy.md.
Use only the fictional company Northline Marine Supply. Use plain ASCII.

Requirements:
- spares_catalogue.csv must have exactly this header and 30-40 data rows:
  part_id,description,category,unit_price_usd,stock_units,lead_time_days,supplier
- Include obvious part IDs such as BRG-6204, VALV-ISO50 and PUMP-CENT-15. Use categories bearings, valves, pumps, electrical, hydraulics, fasteners, filters, seals, couplings.
- Use exactly ten suppliers: Atlas Bearings (Net 45, MOQ 4, warranty 18 months, lead 10 days, approved), Baltic Valve Works (Net 45, MOQ 1, warranty 18 months, lead 14 days, approved), Orca Pump Co (Net 30, MOQ 1, warranty 24 months, lead 21 days, approved), Delta Marine Electrics (Net 30, MOQ 4, warranty 12 months, lead 7 days, approved), Sunbelt Hydraulics (Net 60, MOQ 2, warranty 12 months, lead 28 days, approved), Keel Fasteners (Net 30, MOQ 50, warranty 6 months, lead 5 days, approved), Polaris Filters (Net 30, MOQ 12, warranty 6 months, lead 9 days, approved), Bluewater Seals (Net 30, MOQ 6, warranty 12 months, lead 12 days, approved), Trident Couplings (Net 30, MOQ 2, warranty 12 months, lead 16 days, RESTRICTED), Halyard Precision (Net 30, MOQ 2, warranty 12 months, lead 10 days, approved but no catalogue lines).
- Keep lead_time_days constant for each supplier across all CSV rows. Never contradict the supplier terms table.
- Both Markdown documents must be 600-1000 words with a single "#" title and "##" headings. Effective date for both is 15 January 2026; previous versions effective 1 September 2025.
- State that the catalogue is a snapshot at 08:00 UTC on 15 January 2026 and is not live pricing or live stock.
- Prices are USD ex-works Rotterdam and exclude VAT, GST, customs duty, freight and insurance. Singapore destination may have 9% GST with an exemption certificate on file; EU VAT rates are not stored. No customs classification or origin data.
- Approval thresholds by order subtotal before tax/duty/freight: under 500 USD line manager; 500-2499 USD inclusive Procurement Officer; 2500-9999 USD inclusive Procurement Manager; 10000 USD or more CFO. No splitting orders.
- Restricted rule: Trident Couplings purchase orders above 2000 USD need written Steel Broker desk approval in addition to normal threshold.
- Include worked totals: 12 x FLT-HYD-10 at 14.75 = 177.00 USD; 4 x PUMP-CENT-15 at 1240.00 = 4960.00 USD; 2 x CPLG-SPLINE-60 at 312.00 = 624.00 USD; 8 x CPLG-SPLINE-60 = 2496.00 USD.
- Include refusal boundaries: no legal advice, no contract interpretation, no customs classification, no live pricing or stock claims, no guaranteed delivery dates, no tax or landed-cost calculation, no HR or medical questions, no invented part IDs; refer to procurement@northlinemarine.example.
- Include named contacts: suppliers@northlinemarine.example, procurement@northlinemarine.example, Procurement Wiki, Steel Broker desk.
- Write in a neutral internal-procurement tone with concrete numbers in every relevant section.

Output only the three files with their full content.
```
