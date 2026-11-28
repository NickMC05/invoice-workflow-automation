# Invoice Workflow Automation

A small Python command-line project that processes invoice JSON files from a local input folder. It checks each invoice against vendor lists and business rules, routes the file by outcome, and records the result in a CSV log.

## What it does

For each invoice, the script checks for required fields, verifies the vendor, checks whether the invoice number has already been logged, compares the subtotal plus tax with the stated total, and applies a fixed approval threshold of 60,000.

Invoices are copied into an approval, rejection, or human-review folder. Each result is also appended to `invoice_processing_log.csv`.

## Requirements

- Python 3
- No third-party packages; the script uses the Python standard library

## Run

From the repository root:

```bash
python3 main.py
