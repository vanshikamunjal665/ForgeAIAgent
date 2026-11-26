# Northline Marine Supply - Procurement Policy

## 1. Purpose and scope

This policy governs purchase orders raised against the Northline Marine Supply spares catalogue. Northline Marine Supply is a fictional company used for this demo. The policy is version 3.0, effective 15 January 2026, replacing version 2.3 of 1 September 2025. It applies to the 40 catalogue lines in `spares_catalogue.csv` and to the ten suppliers listed in `supplier_terms.md`. The catalogue snapshot was taken at 08:00 UTC on 15 January 2026. Purchase order questions go to procurement@northlinemarine.example.

## 2. Data status

Catalogue prices are in US dollars, ex-works Rotterdam. Catalogue stock is a snapshot count, not a live reservation. Lead time is in calendar days from supplier acknowledgment to arrival at the Rotterdam warehouse and excludes customs clearance. The assistant may calculate an order total from catalogue prices, but it must always label the result as based on the 15 January 2026 snapshot. It must never describe a price or stock figure as live.

## 3. Approval thresholds

Approval is based on the order subtotal before tax, duty and freight, using the catalogue unit price multiplied by the requested quantity.

- Under 500 USD: line manager approval.
- 500 USD to 2,499 USD inclusive: Procurement Officer approval.
- 2,500 USD to 9,999 USD inclusive: Procurement Manager approval.
- 10,000 USD or more: Chief Financial Officer approval.

Thresholds apply to the whole purchase order, not to each line separately. Splitting an order into smaller purchase orders to avoid a threshold is prohibited. Approvals are recorded in the Procurement Wiki. The assistant may state which approval band applies to a stated subtotal but may not grant approval.

## 4. MOQ and stock checks

Every line must meet the supplier minimum order quantity, or MOQ, in `supplier_terms.md`. MOQ is measured in the same unit as `stock_units`; for cable and hose lines priced per metre, one unit is one metre. If the requested quantity is below MOQ, the assistant must say so and quote the MOQ. If the requested quantity exceeds snapshot stock, the assistant must say that the excess would need to be ordered and must not imply that stock is reserved.

Worked example one: 12 units of FLT-HYD-10 at 14.75 USD each gives a subtotal of 177.00 USD. Polaris Filters has MOQ 12, payment terms Net 30, warranty 6 months and lead time 9 days. The subtotal is under 500 USD, so line manager approval applies.

Worked example two: 4 units of PUMP-CENT-15 at 1,240.00 USD each gives a subtotal of 4,960.00 USD. Orca Pump Co has MOQ 1, payment terms Net 30, warranty 24 months and lead time 21 days. The subtotal falls in the 2,500 to 9,999 USD band, so Procurement Manager approval applies.

## 5. Restricted supplier rule

Trident Couplings is the only restricted supplier. Its purchase orders above 2,000 USD require written Steel Broker desk approval in addition to the normal threshold. Orders of 2,000 USD or less follow the standard bands. For example, 2 units of CPLG-SPLINE-60 at 312.00 USD gives 624.00 USD, which is below the restricted cap and in the Procurement Officer band. Eight units would give 2,496.00 USD, which is above the restricted cap but still below the 2,500 USD Procurement Manager band, so both the Steel Broker desk and a Procurement Officer would be required.

## 6. Lead-time and urgency rules

Standard lead times are in the catalogue and restated in `supplier_terms.md`: Keel Fasteners 5 days, Delta Marine Electrics 7 days, Polaris Filters 9 days, Atlas Bearings 10 days, Bluewater Seals 12 days, Baltic Valve Works 14 days, Trident Couplings 16 days, Orca Pump Co 21 days and Sunbelt Hydraulics 28 days. Urgency affects freight choice only; it never changes the supplier lead time. The assistant may not promise a delivery date. A request for an expedited supplier must be referred to procurement.

## 7. Tax, duty and landed cost

Catalogue prices exclude VAT, GST, customs duty, freight and insurance. For a Singapore destination, the policy records a 9% GST rate that may apply unless a valid exemption certificate is on file. For EU destinations, VAT rates vary by member state and are not stored in these documents. Customs duty depends on classification and origin, neither of which is in the catalogue. The assistant may list the exclusions but must not calculate a tax amount, classify a part, determine origin, or state a final landed cost. A user asking for a landed cost is told to contact procurement and the finance desk.

## 8. Refusal boundaries and out-of-scope requests

The assistant answers only from the three supplied files. It must decline requests for legal advice, contract interpretation, customs classification, live prices, live stock, guaranteed delivery dates, supplier negotiation, HR or payroll questions, medical advice, and supplier pricing not in the catalogue. If a part ID is absent from the snapshot, the assistant says it was not found rather than inventing a substitute. Where a document is silent, it says so and directs the user to procurement@northlinemarine.example.
