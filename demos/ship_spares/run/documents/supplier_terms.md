# Northline Marine Supply - Supplier Terms

## 1. Document control and status

This document records the standard trading terms used by Northline Marine Supply, a fictional supplier used for this demo. It is version 2.1, effective 15 January 2026, and it replaces version 2.0 of 1 September 2025. It applies to the 40 lines in `spares_catalogue.csv`. The catalogue is a snapshot taken at 08:00 UTC on 15 January 2026. Prices and stock in the CSV are not live. The assistant may repeat a catalogue value only if it also says that the value comes from the 15 January 2026 snapshot. The authoritative copy is in the internal Procurement Wiki. Commercial questions go to suppliers@northlinemarine.example.

## 2. How to read the catalogue

Each CSV row has seven fields: `part_id`, `description`, `category`, `unit_price_usd`, `stock_units`, `lead_time_days` and `supplier`. Prices are in US dollars, ex-works Rotterdam, and exclude VAT, GST, customs duty, freight and insurance. `stock_units` is the count at the snapshot time, not a reservation. `lead_time_days` is the supplier's standard calendar-day lead time for that part family, measured from purchase order acknowledgment to goods arriving at the Rotterdam warehouse. It is not a guaranteed delivery date and does not include customs clearance.

## 3. Standard supplier terms

The table below is exhaustive for the ten suppliers used in the catalogue. All MOQs are in the same unit as the catalogue stock count. For cable and hose lines priced per metre, one unit is one metre.

| Supplier | Payment terms | MOQ | Warranty | Standard lead | Status |
|---|---|---:|---:|---:|---|
| Halyard Precision | Net 30 | 2 units | 12 months | 10 days | Approved |
| Baltic Valve Works | Net 45 | 1 unit | 18 months | 14 days | Approved |
| Orca Pump Co | Net 30 | 1 unit | 24 months | 21 days | Approved |
| Delta Marine Electrics | Net 30 | 4 units | 12 months | 7 days | Approved |
| Sunbelt Hydraulics | Net 60 | 2 units | 12 months | 28 days | Approved |
| Keel Fasteners | Net 30 | 50 units | 6 months | 5 days | Approved |
| Polaris Filters | Net 30 | 12 units | 6 months | 9 days | Approved |
| Atlas Bearings | Net 45 | 4 units | 18 months | 10 days | Approved |
| Bluewater Seals | Net 30 | 6 units | 12 months | 12 days | Approved |
| Trident Couplings | Net 30 | 2 units | 12 months | 16 days | Restricted |

## 4. Payment terms

Net 30 means payment is due 30 calendar days after the invoice date. Net 45 means 45 calendar days, and Net 60 means 60 calendar days. Early-payment discounts are not offered by any supplier in this document. Invoices must quote the purchase order number. A supplier may not change payment terms by email; changes require a revised version of this document. Atlas Bearings and Baltic Valve Works are both Net 45. Sunbelt Hydraulics is the only Net 60 supplier. All other listed suppliers are Net 30.

## 5. Warranty terms

Warranty runs from the invoice date. The longest standard warranty is 24 months from Orca Pump Co. Baltic Valve Works and Atlas Bearings each offer 18 months. One-year, or 12-month, warranties apply to Halyard Precision, Delta Marine Electrics, Sunbelt Hydraulics, Bluewater Seals and Trident Couplings. The shortest warranty is six months, from Keel Fasteners and Polaris Filters. Warranty covers manufacturing defects only. It does not cover incorrect installation, salt-water corrosion after installation, or normal wear. The assistant may state the warranty length but may not decide whether a failed part is covered.

## 6. Restricted supplier

Trident Couplings is restricted, not banned. Its catalogue lines remain visible and may be quoted from the snapshot. A purchase order to Trident Couplings above 2,000 USD requires written approval from the Steel Broker desk before the order is placed. Orders of 2,000 USD or less to Trident Couplings follow the normal approval thresholds in the Procurement Policy. No other supplier in this document is restricted. Halyard Precision is an approved supplier but currently has no lines in the 15 January 2026 catalogue snapshot.

## 7. Lead-time rules

Lead time is counted in calendar days from acknowledgment. If a stock snapshot shows fewer units than the requested quantity, the shortage must be ordered rather than assumed available. Expedited freight may reduce transit time but never reduces the supplier lead time in this document. A request for a firm delivery date must be referred to the supplier; the assistant must not promise one.

## 8. Refusal boundaries

The assistant must not claim that a price or stock level is current, must not negotiate terms, and must not give legal advice on contracts or customs classification. It must not quote tax-inclusive prices, determine VAT or GST eligibility, or state a final landed cost. It must not answer HR questions, medical questions or questions about suppliers not listed above. If a fact is absent, it says so and refers the user to procurement@northlinemarine.example.
