import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).parent / "golden.csv"
REFUSAL = "I can't find this in the documents."

# (category, question, reference answer, expected files separated by |)
ROWS = [
    # ---- single: one fact, one document ----
    ("single", "What is the home office stipend in Version 1.0 of the Remote Work Policy?", "$50 per month.", "remote-work-policy-v1.pdf"),
    ("single", "What is the home office stipend in Version 2.0 of the Remote Work Policy?", "$75 per month.", "remote-work-policy-v2.pdf"),
    ("single", "After how many days of employment can an employee work remotely under Version 1.0?", "After 90 days of employment.", "remote-work-policy-v1.pdf"),
    ("single", "How many days per week must remote employees be in the office under Version 2.0?", "At least 2 days per week.", "remote-work-policy-v2.pdf"),
    ("single", "How many paid time off days do full-time employees get per year?", "20 days per year, accrued monthly.", "paid-time-off-policy.pdf"),
    ("single", "How many unused PTO days can be carried over into the next year?", "A maximum of 5 days.", "paid-time-off-policy.pdf"),
    ("single", "How far in advance must a time off request of more than 3 consecutive days be submitted?", "At least 14 days in advance.", "paid-time-off-policy.pdf"),
    ("single", "How much are meals reimbursed per day while traveling?", "Up to $60 per day.", "expense-reimbursement-policy.pdf"),
    ("single", "What expense amount requires prior approval from a department manager?", "Any single expense over $500.", "expense-reimbursement-policy.pdf"),
    ("single", "Within how many days must expense receipts be submitted?", "Within 30 days of the expense date.", "expense-reimbursement-policy.pdf"),
    ("single", "What is the minimum password length?", "At least 14 characters.", "password-and-access-policy.pdf"),
    ("single", "How often must privileged account passwords be rotated?", "Every 90 days.", "password-and-access-policy.pdf"),
    ("single", "How quickly must access be removed for a departing employee?", "Within 24 hours of their last day.", "password-and-access-policy.pdf"),
    ("single", "How long are financial records retained?", "7 years.", "data-retention-policy.pdf"),
    ("single", "How long are system and access logs retained?", "90 days.", "data-retention-policy.pdf"),
    ("single", "Within how many hours must a suspected security incident be reported to the Security team?", "Within 24 hours of discovery.", "incident-response-policy.pdf"),
    ("single", "How fast must a Severity 1 security incident get a response?", "Within 1 hour.", "incident-response-policy.pdf"),
    ("single", "How many quotes are required for purchases between $2,500 and $25,000?", "At least 3 written quotes.", "procurement-policy.pdf"),
    ("single", "What is the maximum hotel reimbursement per night in major cities?", "Up to $220 per night.", "travel-policy.pdf"),
    ("single", "What percent of salary does the company match for 401(k) contributions?", "Up to 4 percent of salary.", "employee-benefits-handbook.pdf"),
    ("single", "How many weeks of paid parental leave do primary caregivers receive?", "16 weeks.", "employee-benefits-handbook.pdf"),
    ("single", "What is the monthly subscription fee in the Acme Cloud agreement?", "$4,800 per month.", "saas-agreement-acme-cloud.pdf"),
    ("single", "What uptime does Acme Cloud guarantee?", "99.9 percent monthly uptime.", "saas-agreement-acme-cloud.pdf"),
    ("single", "How long do confidentiality obligations survive after the Orion Labs NDA ends?", "5 years after termination.", "mutual-nda-orion-labs.pdf"),
    ("single", "What is the monthly base rent in the office lease?", "$12,500 per month.", "office-lease-agreement.pdf"),
    ("single", "How many hours does the processor have to notify the controller of a personal data breach under the DPA?", "Within 48 hours of becoming aware.", "data-processing-agreement.pdf"),
    ("single", "How long is the refund window in the customer Terms of Service?", "30 days from the initial purchase.", "terms-of-service.pdf"),
    ("single", "How quickly must a lost or stolen personal device be reported to IT?", "Within 4 hours.", "byod-policy.pdf"),
    # ---- conflict: versions disagree ----
    ("conflict", "How many days notice are needed to terminate the BluePeak agreement?", "It depends on the version: 30 days written notice under the 2023 agreement, and 90 days under the 2025 renewal, which replaces it.", "vendor-agreement-bluepeak-2023.pdf|vendor-agreement-bluepeak-2025.pdf"),
    ("conflict", "What are the BluePeak payment terms?", "Net 30 days under the 2023 agreement and net 45 days under the 2025 renewal.", "vendor-agreement-bluepeak-2023.pdf|vendor-agreement-bluepeak-2025.pdf"),
    ("conflict", "What is the liability cap in the BluePeak agreement?", "$250,000 under the 2023 agreement and $500,000 under the 2025 renewal.", "vendor-agreement-bluepeak-2023.pdf|vendor-agreement-bluepeak-2025.pdf"),
    ("conflict", "What is the home office stipend?", "$75 per month under Version 2.0 (2025), which supersedes Version 1.0 where it was $50 per month.", "remote-work-policy-v1.pdf|remote-work-policy-v2.pdf"),
    ("conflict", "What is the current BluePeak termination notice period?", "90 days written notice under the 2025 renewal, which replaces the 2023 agreement.", "vendor-agreement-bluepeak-2025.pdf"),
    ("conflict", "How long must a new employee wait before being eligible for remote work?", "90 days under Version 1.0 and 60 days under Version 2.0, which supersedes it.", "remote-work-policy-v1.pdf|remote-work-policy-v2.pdf"),
    # ---- multi: needs two documents ----
    ("multi", "How much did the home office stipend increase between Version 1.0 and Version 2.0?", "It increased by $25 per month, from $50 to $75.", "remote-work-policy-v1.pdf|remote-work-policy-v2.pdf"),
    ("multi", "How fast must customers be notified of a breach, and how fast must a processor notify the controller?", "Customers must be notified within 72 hours of a confirmed breach, and the processor must notify the controller within 48 hours.", "incident-response-policy.pdf|data-processing-agreement.pdf"),
    # ---- unanswerable: correct answer is a refusal ----
    ("unanswerable", "What is the company policy on bringing pets to the office?", REFUSAL, ""),
    ("unanswerable", "What is the office dress code?", REFUSAL, ""),
    ("unanswerable", "How much is the annual performance bonus?", REFUSAL, ""),
    ("unanswerable", "Who is the CEO of Northwind Systems?", REFUSAL, ""),
    ("unanswerable", "What is the company's sabbatical leave policy?", REFUSAL, ""),
    ("unanswerable", "How much is the stipend for a standing desk?", REFUSAL, ""),
    ("unanswerable", "How many days notice are needed to terminate the Acme Cloud agreement for cause?", REFUSAL, ""),
    ("unanswerable", "What is the capital of France?", REFUSAL, ""),
]

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "split", "category", "user_input", "reference", "expected_files", "answerable"])
    for i, (cat, q, ref, files) in enumerate(ROWS, 1):
        split = "hidden" if i % 3 == 0 else "dev"
        w.writerow([f"q{i:03d}", split, cat, q, ref, files, cat != "unanswerable"])

# ---- checks ----
pdfs = {p.name for p in (ROOT / "data" / "pdfs").glob("*.pdf")}
bad = [f for _, _, _, files in ROWS for f in files.split("|") if f and f not in pdfs]
print("questions:", len(ROWS))
for cat in ["single", "conflict", "multi", "unanswerable"]:
    print(f"  {cat}: {sum(r[0] == cat for r in ROWS)}")
print("hidden:", sum(i % 3 == 0 for i in range(1, len(ROWS) + 1)))
print("missing files:", bad or "none")