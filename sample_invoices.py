"""15 varied sample invoices and receipts with ground-truth labels for testing and accuracy evaluation."""

from typing import Any, Dict, List


SAMPLE_INVOICES: List[Dict[str, Any]] = [
    {
        "id": "sample_01",
        "title": "01. Cloud Hosting Invoice (TechCorp)",
        "category": "SaaS / Cloud",
        "raw_text": """TECHCORP CLOUD SERVICES INC.
450 Mission Street, San Francisco, CA 94105
TAX INVOICE

Invoice Number: INV-TC-2026-0841
Invoice Date: 2026-10-05
Currency: USD
Bill To: Northstar Analytics LLC

Description                         Qty    Unit Price    Amount
-----------------------------------------------------------------
Cloud Compute Cluster (c5.2xlarge)    4       $120.00    $480.00
Managed PostgreSQL Database           2        $65.00    $130.00
Object Storage 5TB Tier               1        $45.00     $45.00
-----------------------------------------------------------------
Subtotal:                                                $655.00
Tax (9%):                                                 $58.95
TOTAL DUE:                                               $713.95
""",
        "ground_truth": {
            "vendor_name": "TechCorp Cloud Services Inc.",
            "invoice_number": "INV-TC-2026-0841",
            "date": "2026-10-05",
            "currency": "USD",
            "line_items": [
                {"description": "Cloud Compute Cluster (c5.2xlarge)", "quantity": 4.0, "unit_price": 120.0, "line_total": 480.0},
                {"description": "Managed PostgreSQL Database", "quantity": 2.0, "unit_price": 65.0, "line_total": 130.0},
                {"description": "Object Storage 5TB Tier", "quantity": 1.0, "unit_price": 45.0, "line_total": 45.0},
            ],
            "subtotal": 655.00,
            "tax": 58.95,
            "total": 713.95,
        },
    },
    {
        "id": "sample_02",
        "title": "02. Coffee Shop Receipt (Blue Harbor Roasters)",
        "category": "Cafe / POS Receipt",
        "raw_text": """BLUE HARBOR ROASTERS
78 Pier Ave, Seattle, WA
Receipt #: RCP-88412
Date: 11/02/2026 08:42 AM

2 x Oat Milk Cortado @ $5.25         $10.50
1 x Almond Croissant @ $4.75          $4.75
1 x Single-Origin Beans 250g @ $16.50 $16.50

SUBTOTAL:                            $31.75
SALES TAX:                            $2.86
TOTAL PAID (VISA 4412):              $34.61
Thank you for visiting!
""",
        "ground_truth": {
            "vendor_name": "Blue Harbor Roasters",
            "invoice_number": "RCP-88412",
            "date": "2026-11-02",
            "currency": "USD",
            "line_items": [
                {"description": "Oat Milk Cortado", "quantity": 2.0, "unit_price": 5.25, "line_total": 10.50},
                {"description": "Almond Croissant", "quantity": 1.0, "unit_price": 4.75, "line_total": 4.75},
                {"description": "Single-Origin Beans 250g", "quantity": 1.0, "unit_price": 16.50, "line_total": 16.50},
            ],
            "subtotal": 31.75,
            "tax": 2.86,
            "total": 34.61,
        },
    },
    {
        "id": "sample_03",
        "title": "03. Freelance Design Invoice (Studio Maya)",
        "category": "Freelance Consulting",
        "raw_text": """STUDIO MAYA DESIGN
Independent Creative Consultancy
Invoice No: SMD-2026-119
Date Issued: September 18, 2026

Client: BrightLeaf Foods

Item / Service                       Hours/Qty   Rate      Total
Brand Identity & Logo Exploration           12   $85.00   $1,020.00
UI Prototype Revisions                       6   $85.00     $510.00
Typography Licensing Fee                     1  $140.00     $140.00

Subtotal: $1,670.00
Tax: $0.00 (Exempt Services)
Total Amount Due: $1,670.00
""",
        "ground_truth": {
            "vendor_name": "Studio Maya Design",
            "invoice_number": "SMD-2026-119",
            "date": "2026-09-18",
            "currency": "USD",
            "line_items": [
                {"description": "Brand Identity & Logo Exploration", "quantity": 12.0, "unit_price": 85.0, "line_total": 1020.0},
                {"description": "UI Prototype Revisions", "quantity": 6.0, "unit_price": 85.0, "line_total": 510.0},
                {"description": "Typography Licensing Fee", "quantity": 1.0, "unit_price": 140.0, "line_total": 140.0},
            ],
            "subtotal": 1670.00,
            "tax": 0.00,
            "total": 1670.00,
        },
    },
    {
        "id": "sample_04",
        "title": "04. Office Supplies & Hardware (Apex Office Depot)",
        "category": "B2B Office Supplies",
        "raw_text": """APEX OFFICE DEPOT
1900 Commerce Blvd, Austin, TX 78701
Invoice # AOD-55301
Date: 2026-10-14

Line Items:
1. Ergonomic Mesh Desk Chair | Qty: 3 | Unit Price: $219.99 | Line Total: $659.97
2. USB-C Docking Station     | Qty: 4 | Unit Price: $89.50  | Line Total: $358.00
3. A4 Copy Paper Carton      | Qty: 5 | Unit Price: $34.00  | Line Total: $170.00

Subtotal: $1,187.97
Tax (8%): $95.04
Grand Total: $1,283.01
""",
        "ground_truth": {
            "vendor_name": "Apex Office Depot",
            "invoice_number": "AOD-55301",
            "date": "2026-10-14",
            "currency": "USD",
            "line_items": [
                {"description": "Ergonomic Mesh Desk Chair", "quantity": 3.0, "unit_price": 219.99, "line_total": 659.97},
                {"description": "USB-C Docking Station", "quantity": 4.0, "unit_price": 89.50, "line_total": 358.00},
                {"description": "A4 Copy Paper Carton", "quantity": 5.0, "unit_price": 34.00, "line_total": 170.00},
            ],
            "subtotal": 1187.97,
            "tax": 95.04,
            "total": 1283.01,
        },
    },
    {
        "id": "sample_05",
        "title": "05. Restaurant Bill (Bistro Verde)",
        "category": "Restaurant",
        "raw_text": """BISTRO VERDE
312 Oak St, Chicago, IL
Check #: CHK-4092
Date: 2026-11-11

2  Margherita Wood-Fired Pizza    18.00    36.00
1  Truffle Mushroom Risotto       24.50    24.50
3  Sparkling Mineral Water         4.50    13.50

Subtotal:                                  74.00
State & City Tax (9%):                      6.66
Total:                                    $80.66
""",
        "ground_truth": {
            "vendor_name": "Bistro Verde",
            "invoice_number": "CHK-4092",
            "date": "2026-11-11",
            "currency": "USD",
            "line_items": [
                {"description": "Margherita Wood-Fired Pizza", "quantity": 2.0, "unit_price": 18.00, "line_total": 36.00},
                {"description": "Truffle Mushroom Risotto", "quantity": 1.0, "unit_price": 24.50, "line_total": 24.50},
                {"description": "Sparkling Mineral Water", "quantity": 3.0, "unit_price": 4.50, "line_total": 13.50},
            ],
            "subtotal": 74.00,
            "tax": 6.66,
            "total": 80.66,
        },
    },
    {
        "id": "sample_06",
        "title": "06. Grocery Receipt (FreshMart Supermarket)",
        "category": "Grocery Retail",
        "raw_text": """FRESHMART SUPERMARKET
Store #104 - Portland, OR
Receipt Number: FM-771904
Date: Nov 08, 2026

Organic Hass Avocados        4 x $1.75     $7.00
Whole Wheat Sourdough Loaf   2 x $4.99     $9.98
Free-Range Eggs 12ct         2 x $5.49    $10.98
Cold-Pressed Olive Oil 750ml 1 x $14.50   $14.50

SUBTOTAL                                  $42.46
TAX                                        $1.70
BALANCE DUE / TOTAL                       $44.16
""",
        "ground_truth": {
            "vendor_name": "FreshMart Supermarket",
            "invoice_number": "FM-771904",
            "date": "2026-11-08",
            "currency": "USD",
            "line_items": [
                {"description": "Organic Hass Avocados", "quantity": 4.0, "unit_price": 1.75, "line_total": 7.00},
                {"description": "Whole Wheat Sourdough Loaf", "quantity": 2.0, "unit_price": 4.99, "line_total": 9.98},
                {"description": "Free-Range Eggs 12ct", "quantity": 2.0, "unit_price": 5.49, "line_total": 10.98},
                {"description": "Cold-Pressed Olive Oil 750ml", "quantity": 1.0, "unit_price": 14.50, "line_total": 14.50},
            ],
            "subtotal": 42.46,
            "tax": 1.70,
            "total": 44.16,
        },
    },
    {
        "id": "sample_07",
        "title": "07. Medical Clinic Receipt (CarePlus)",
        "category": "Healthcare",
        "raw_text": """CAREPLUS MEDICAL CENTER
Patient Billing Statement
Statement #: MED-2026-3310
Visit Date: 2026-08-29

Services Provided:
- General Physician Consultation (1 x $150.00): $150.00
- Complete Blood Count Lab Panel (1 x $65.00): $65.00
- Vitamin D Screening (1 x $45.00): $45.00

Subtotal: $260.00
Tax: $0.00
Total Patient Responsibility: $260.00
""",
        "ground_truth": {
            "vendor_name": "CarePlus Medical Center",
            "invoice_number": "MED-2026-3310",
            "date": "2026-08-29",
            "currency": "USD",
            "line_items": [
                {"description": "General Physician Consultation", "quantity": 1.0, "unit_price": 150.00, "line_total": 150.00},
                {"description": "Complete Blood Count Lab Panel", "quantity": 1.0, "unit_price": 65.00, "line_total": 65.00},
                {"description": "Vitamin D Screening", "quantity": 1.0, "unit_price": 45.00, "line_total": 45.00},
            ],
            "subtotal": 260.00,
            "tax": 0.00,
            "total": 260.00,
        },
    },
    {
        "id": "sample_08",
        "title": "08. Telecom & Utility Bill (Metro Fiber & Power)",
        "category": "Utilities",
        "raw_text": """METRO FIBER & POWER
Monthly Business Statement
Account Invoice: MFP-908122
Billing Date: 2026-10-01

Charges:
Business Fiber 1Gbps Plan   Qty 1   $89.99   $89.99
Static IPv4 Address Block   Qty 1   $15.00   $15.00
Router Equipment Rental     Qty 1   $10.00   $10.00

Subtotal: $114.99
Regulatory & Utility Tax: $10.35
Total Due: $125.34
""",
        "ground_truth": {
            "vendor_name": "Metro Fiber & Power",
            "invoice_number": "MFP-908122",
            "date": "2026-10-01",
            "currency": "USD",
            "line_items": [
                {"description": "Business Fiber 1Gbps Plan", "quantity": 1.0, "unit_price": 89.99, "line_total": 89.99},
                {"description": "Static IPv4 Address Block", "quantity": 1.0, "unit_price": 15.00, "line_total": 15.00},
                {"description": "Router Equipment Rental", "quantity": 1.0, "unit_price": 10.00, "line_total": 10.00},
            ],
            "subtotal": 114.99,
            "tax": 10.35,
            "total": 125.34,
        },
    },
    {
        "id": "sample_09",
        "title": "09. Freight Shipping Invoice (SwiftHaul Logistics)",
        "category": "Logistics & Freight",
        "raw_text": """SWIFTHAUL LOGISTICS LLC
Freight & Cold-Chain Transport
Invoice #: SHL-78420
Date: 2026-09-25

Item Description                  Qty    Unit Rate     Line Total
Standard Pallet Freight             6      $145.00        $870.00
Refrigerated Cargo Handling         2      $110.00        $220.00
Fuel Surcharge                      1       $68.50         $68.50

Subtotal: $1,158.50
Tax (8%): $92.68
Total Invoice Amount: $1,251.18
""",
        "ground_truth": {
            "vendor_name": "SwiftHaul Logistics LLC",
            "invoice_number": "SHL-78420",
            "date": "2026-09-25",
            "currency": "USD",
            "line_items": [
                {"description": "Standard Pallet Freight", "quantity": 6.0, "unit_price": 145.00, "line_total": 870.00},
                {"description": "Refrigerated Cargo Handling", "quantity": 2.0, "unit_price": 110.00, "line_total": 220.00},
                {"description": "Fuel Surcharge", "quantity": 1.0, "unit_price": 68.50, "line_total": 68.50},
            ],
            "subtotal": 1158.50,
            "tax": 92.68,
            "total": 1251.18,
        },
    },
    {
        "id": "sample_10",
        "title": "10. Hotel Stay Folio (Grandview Plaza Hotel)",
        "category": "Hospitality / Travel",
        "raw_text": """GRANDVIEW PLAZA HOTEL
100 Harbor View Drive, San Diego, CA
Guest Folio #: GPH-61904
Check-out Date: 2026-10-22

Folio Details:
Deluxe King Room Nightly Rate (3 nights x $210.00)    $630.00
Daily Resort & Wi-Fi Fee (3 days x $25.00)            $75.00
Room Service Breakfast (2 x $28.00)                   $56.00

Subtotal:                                            $761.00
Occupancy Tax (12%):                                  $91.32
Total Charged:                                       $852.32
""",
        "ground_truth": {
            "vendor_name": "Grandview Plaza Hotel",
            "invoice_number": "GPH-61904",
            "date": "2026-10-22",
            "currency": "USD",
            "line_items": [
                {"description": "Deluxe King Room Nightly Rate", "quantity": 3.0, "unit_price": 210.00, "line_total": 630.00},
                {"description": "Daily Resort & Wi-Fi Fee", "quantity": 3.0, "unit_price": 25.00, "line_total": 75.00},
                {"description": "Room Service Breakfast", "quantity": 2.0, "unit_price": 28.00, "line_total": 56.00},
            ],
            "subtotal": 761.00,
            "tax": 91.32,
            "total": 852.32,
        },
    },
    {
        "id": "sample_11",
        "title": "11. Auto Repair Invoice (Precision Auto Works)",
        "category": "Automotive Service",
        "raw_text": """PRECISION AUTO WORKS
Work Order / Invoice: PAW-10488
Service Date: 2026-11-04

1. Full Synthetic Oil & Filter Service   Qty: 1     Rate: $89.00    Total: $89.00
2. Front Ceramic Brake Pads Set          Qty: 1     Rate: $135.00   Total: $135.00
3. Mechanic Labor Hours                  Qty: 2.5   Rate: $95.00    Total: $237.50

Parts & Labor Subtotal: $461.50
Sales Tax: $36.92
Total Due: $498.42
""",
        "ground_truth": {
            "vendor_name": "Precision Auto Works",
            "invoice_number": "PAW-10488",
            "date": "2026-11-04",
            "currency": "USD",
            "line_items": [
                {"description": "Full Synthetic Oil & Filter Service", "quantity": 1.0, "unit_price": 89.00, "line_total": 89.00},
                {"description": "Front Ceramic Brake Pads Set", "quantity": 1.0, "unit_price": 135.00, "line_total": 135.00},
                {"description": "Mechanic Labor Hours", "quantity": 2.5, "unit_price": 95.00, "line_total": 237.50},
            ],
            "subtotal": 461.50,
            "tax": 36.92,
            "total": 498.42,
        },
    },
    {
        "id": "sample_12",
        "title": "12. Digital Marketing Invoice (Pulse Media Group)",
        "category": "Marketing Agency",
        "raw_text": """PULSE MEDIA GROUP
Creative & Performance Marketing
Invoice No: PMG-2026-092
Date: 2026-10-30

Line Items:
- Paid Social Campaign Management | Qty 1 | $1,200.00 | $1,200.00
- Short-Form Video Ad Production  | Qty 4 |   $250.00 | $1,000.00
- Monthly Analytics & Attribution | Qty 1 |   $300.00 |   $300.00

Subtotal: $2,500.00
Tax (8%): $200.00
Total Payable: $2,700.00
""",
        "ground_truth": {
            "vendor_name": "Pulse Media Group",
            "invoice_number": "PMG-2026-092",
            "date": "2026-10-30",
            "currency": "USD",
            "line_items": [
                {"description": "Paid Social Campaign Management", "quantity": 1.0, "unit_price": 1200.00, "line_total": 1200.00},
                {"description": "Short-Form Video Ad Production", "quantity": 4.0, "unit_price": 250.00, "line_total": 1000.00},
                {"description": "Monthly Analytics & Attribution", "quantity": 1.0, "unit_price": 300.00, "line_total": 300.00},
            ],
            "subtotal": 2500.00,
            "tax": 200.00,
            "total": 2700.00,
        },
    },
    {
        "id": "sample_13",
        "title": "13. Pharmacy Receipt (CityCare Pharmacy)",
        "category": "Pharmacy",
        "raw_text": """CITYCARE PHARMACY
412 Maple Avenue, Boston, MA
Receipt: RX-55921
Date: 2026-11-15

1  Amoxicillin 500mg Co-Pay              12.50   12.50
2  Electrolyte Hydration Packets 10ct     9.99   19.98
1  Digital Infrared Thermometer          34.99   34.99

SUBTOTAL:                                       $67.47
TAX:                                             $3.60
TOTAL:                                          $71.07
""",
        "ground_truth": {
            "vendor_name": "CityCare Pharmacy",
            "invoice_number": "RX-55921",
            "date": "2026-11-15",
            "currency": "USD",
            "line_items": [
                {"description": "Amoxicillin 500mg Co-Pay", "quantity": 1.0, "unit_price": 12.50, "line_total": 12.50},
                {"description": "Electrolyte Hydration Packets 10ct", "quantity": 2.0, "unit_price": 9.99, "line_total": 19.98},
                {"description": "Digital Infrared Thermometer", "quantity": 1.0, "unit_price": 34.99, "line_total": 34.99},
            ],
            "subtotal": 67.47,
            "tax": 3.60,
            "total": 71.07,
        },
    },
    {
        "id": "sample_14",
        "title": "14. European Invoice (Nordic Gear GmbH - EUR)",
        "category": "International / DD/MM/YYYY",
        "raw_text": """NORDIC GEAR GMBH
Alsterufer 12, 20354 Hamburg, Germany
Rechnung / Invoice: NG-DE-4418
Datum / Date: 14/03/2026
Currency: EUR

2 x Waterproof Alpine Shell Jacket @ 180.00 EUR = 360.00 EUR
3 x Thermal Merino Base Layer @ 55.00 EUR = 165.00 EUR

Netto / Subtotal: 525.00 EUR
MwSt / VAT (19%): 99.75 EUR
Gesamtbetrag / Total: 624.75 EUR
""",
        "ground_truth": {
            "vendor_name": "Nordic Gear GmbH",
            "invoice_number": "NG-DE-4418",
            "date": "2026-03-14",
            "currency": "EUR",
            "line_items": [
                {"description": "Waterproof Alpine Shell Jacket", "quantity": 2.0, "unit_price": 180.00, "line_total": 360.00},
                {"description": "Thermal Merino Base Layer", "quantity": 3.0, "unit_price": 55.00, "line_total": 165.00},
            ],
            "subtotal": 525.00,
            "tax": 99.75,
            "total": 624.75,
        },
    },
    {
        "id": "sample_15",
        "title": "15. Flawed Receipt Demo (QuickFix Hardware - Mismatch & Missing ID)",
        "category": "Validation Edge Case",
        "raw_text": """QUICKFIX HARDWARE SUPPLY
89 Industrial Way, Denver, CO
Date: 11/18/2026
(Receipt number smudged / unreadable)

1  Heavy Duty Cordless Drill      $119.00    $119.00
2  Multi-Bit Driver Kit            $19.50     $39.00

Subtotal:                                    $158.00
Tax (8%):                                     $12.64
TOTAL CHARGED:                               $185.64
""",
        "ground_truth": {
            "vendor_name": "QuickFix Hardware Supply",
            "invoice_number": None,
            "date": "2026-11-18",
            "currency": "USD",
            "line_items": [
                {"description": "Heavy Duty Cordless Drill", "quantity": 1.0, "unit_price": 119.00, "line_total": 119.00},
                {"description": "Multi-Bit Driver Kit", "quantity": 2.0, "unit_price": 19.50, "line_total": 39.00},
            ],
            "subtotal": 158.00,
            "tax": 12.64,
            "total": 185.64,
        },
    },
]
