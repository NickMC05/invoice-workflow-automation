import csv
import json
import shutil
from pathlib import Path
from datetime import datetime


INPUT_PATH = Path("input")

OUTPUT_PATHS = {
    "approve": Path("output/approve"),
    "invalid_total": Path("output/reject/invalid_total"),
    "amount_exceeded": Path("output/reject/amount_exceeded"),
    "missing_information": Path("output/human_review/missing_information"),
    "duplicate_invoice": Path("output/human_review/duplicate_invoice"),
    "unknown_vendor": Path("output/human_review/unknown_vendor"),
    "suspended_vendor": Path("output/human_review/suspended_vendor")
}

VALID_VENDORS_PATH = Path("data/valid_vendors.csv")
SUSPENDED_VENDORS_PATH = Path("data/suspended_vendors.csv")
CSV_FILE_PATH = Path("invoice_processing_log.csv")


def get_all_invoices():
    invoices = []

    for file in INPUT_PATH.glob("*.json"):
        with open(file, "r", encoding="utf-8-sig") as f:
            invoice = json.load(f)

        invoice["_file"] = file
        invoices.append(invoice)

    return invoices


def load_vendor_list(file_path):
    with open(file_path, "r", encoding="utf-8-sig") as f:
        return {
            row["vendor_name"].strip()
            for row in csv.DictReader(f)
            if row.get("vendor_name")
        }


def is_duplicate_invoice(invoice):
    if not CSV_FILE_PATH.exists():
        return False

    invoice_number = str(invoice.get("invoice_number", "")).strip()

    if not invoice_number:
        return False

    with open(CSV_FILE_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames or "invoice_number" not in reader.fieldnames:
            return False

        for row in reader:
            logged_invoice_number = row.get("invoice_number", "").strip()

            if logged_invoice_number == invoice_number:
                return True

    return False


def invoice_status_check(inv):
    invoice = inv["invoice"]

    required_fields = [
        "invoice_number",
        "vendor",
        "purchase_order",
        "subtotal",
        "tax",
        "total"
    ]

    if any(invoice.get(field) is None for field in required_fields):
        return "missing_information"

    valid_vendors = load_vendor_list(VALID_VENDORS_PATH)
    suspended_vendors = load_vendor_list(SUSPENDED_VENDORS_PATH)

    vendor = str(invoice["vendor"]).strip()

    if vendor not in valid_vendors:
        return "unknown_vendor"

    if vendor in suspended_vendors:
        return "suspended_vendor"

    if is_duplicate_invoice(invoice):
        return "duplicate_invoice"

    subtotal = float(invoice["subtotal"])
    tax = float(invoice["tax"])
    total = float(invoice["total"])

    if round(subtotal + tax, 2) != round(total, 2):
        return "invalid_total"

    if total > 60000:
        return "amount_exceeded"

    return "approve"


def send_data_to_output(inv, status):
    output_path = OUTPUT_PATHS.get(status)

    if output_path is None:
        raise ValueError(f"Invalid invoice status: {status}")

    output_path.mkdir(parents=True, exist_ok=True)

    destination = output_path / inv["_file"].name

    shutil.copy2(inv["_file"], destination)


def update_log_data(inv):
    invoice = inv["invoice"]
    file_exists = CSV_FILE_PATH.exists()

    fields = [
        "timestamp",
        "email_id",
        "invoice_number",
        "vendor",
        "purchase_order",
        "total",
        "status"
    ]

    row = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "email_id": inv.get("email_id", ""),
        "invoice_number": invoice.get("invoice_number", ""),
        "vendor": invoice.get("vendor", ""),
        "purchase_order": invoice.get("purchase_order", ""),
        "total": invoice.get("total", ""),
        "status": inv["status"]
    }

    with open(CSV_FILE_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


def main():
    invoices = get_all_invoices()

    for inv in invoices:
        status = invoice_status_check(inv)
        inv["status"] = status

        send_data_to_output(inv, status)
        update_log_data(inv)

        print(f"{inv['_file'].name}: {status}")

    print(f"\nProcessed {len(invoices)} invoice(s).")
    print("Automation completed!")


if __name__ == "__main__":
    main()
