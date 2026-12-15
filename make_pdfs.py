"""Generate 22 synthetic company PDFs (policies + contracts) with version-conflict traps.

Run:  python make_pdfs.py
Output: ./pdfs/*.pdf and ./docs_manifest.csv
"""
import csv
import textwrap
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent / "pdfs"
OUT.mkdir(exist_ok=True)
ORG = "Northwind Systems Inc."

FILLER = [
    "This {t} applies to all {org} personnel, contractors and authorized third parties unless a written exception has been approved.",
    "Questions about the interpretation of this {t} should be directed in writing to the responsible department.",
    "Where this {t} conflicts with applicable law, the law prevails and the remaining provisions stay in effect.",
    "Records related to this section must be kept in the approved document system and made available for audit on request.",
    "Managers are responsible for making sure their teams read and understand this {t} within thirty days of onboarding.",
    "Any waiver of a provision in this section must be documented, dated and approved by an authorized officer.",
    "Notices under this {t} must be sent in writing to the contact listed in the final section of this document.",
    "Failure to follow this section may result in corrective action, up to and including termination of the relationship.",
    "Reasonable accommodations will be considered where compliance with this section would cause undue hardship.",
    "This section will be reviewed during each annual review cycle and updated to reflect changes in business needs.",
    "Defined terms in this {t} have the meanings given in the Definitions section and are capitalized where used.",
    "Nothing in this section creates a right to continued engagement or limits the ability of {org} to amend this {t}.",
    "Employees who suspect a violation of this section should report it to their manager, HR or the compliance hotline.",
    "Electronic signatures and electronic copies of this {t} are valid and enforceable to the same extent as originals.",
]

STANDARD = ["Purpose", "Scope", "Definitions", "Roles and Responsibilities", "Exceptions", "Enforcement", "Review and Amendment", "Contact"]

# (file, title, type, version, key sections {title: [key sentences]})
DOCS = [
    ("remote-work-policy-v1", "Remote Work Policy (Version 1.0, 2023)", "policy", {
        "Eligibility": ["Employees become eligible for remote work after 90 days of employment.", "Remote employees must work from the office at least 3 days per week."],
        "Equipment Stipend": ["The home office stipend is $50 per month, paid with regular payroll.", "Stipend requests must be submitted through the HR portal each quarter."],
        "Core Hours": ["Core collaboration hours are 10:00 AM to 3:00 PM local time."],
    }),
    ("remote-work-policy-v2", "Remote Work Policy (Version 2.0, 2025)", "policy", {
        "Eligibility": ["Employees become eligible for remote work after 60 days of employment.", "Remote employees must work from the office at least 2 days per week."],
        "Equipment Stipend": ["The home office stipend is $75 per month, paid with regular payroll.", "This version supersedes Version 1.0 of the Remote Work Policy."],
        "Core Hours": ["Core collaboration hours are 10:00 AM to 2:00 PM local time."],
    }),
    ("paid-time-off-policy", "Paid Time Off Policy", "policy", {
        "Accrual": ["Full-time employees receive 20 days of paid time off per year, accrued monthly.", "Employees may carry over a maximum of 5 unused days into the next calendar year."],
        "Requests": ["Requests for more than 3 consecutive days must be submitted at least 14 days in advance.", "Managers must respond to time off requests within 3 business days."],
        "Holidays": ["The company observes 11 paid holidays each year."],
    }),
    ("expense-reimbursement-policy", "Expense Reimbursement Policy", "policy", {
        "Meals and Travel": ["Meals while traveling are reimbursed up to $60 per day.", "Economy class is required for flights under 6 hours."],
        "Approvals": ["Any single expense over $500 requires prior approval from a department manager.", "Expenses over $5,000 require approval from the Finance Director."],
        "Submission": ["Receipts must be submitted within 30 days of the expense date.", "Reimbursements are paid within 10 business days of approval."],
    }),
    ("password-and-access-policy", "Password and Access Control Policy", "policy", {
        "Passwords": ["Passwords must be at least 14 characters long.", "Passwords must be rotated every 90 days for privileged accounts."],
        "Multi-Factor Authentication": ["Multi-factor authentication is required for all remote access and administrator accounts.", "Hardware security keys are required for production system administrators."],
        "Access Reviews": ["Access rights are reviewed every quarter by system owners.", "Access for departing employees must be removed within 24 hours of their last day."],
    }),
    ("data-retention-policy", "Data Retention Policy", "policy", {
        "Retention Periods": ["Financial records are retained for 7 years.", "Employee email is retained for 3 years.", "System and access logs are retained for 90 days."],
        "Legal Hold": ["When a legal hold is issued, all deletion of relevant records must stop immediately.", "Only the Legal department may release a legal hold."],
        "Disposal": ["Paper records are destroyed by cross-cut shredding and electronic records by secure erasure."],
    }),
    ("incident-response-policy", "Security Incident Response Policy", "policy", {
        "Reporting": ["All suspected security incidents must be reported to the Security team within 24 hours of discovery.", "Reports can be made through the security hotline or the incident portal."],
        "Severity Levels": ["Severity 1 incidents involve confirmed data loss or a production outage and require a response within 1 hour.", "Severity 2 incidents require a response within 4 hours."],
        "Customer Notification": ["Affected customers must be notified of a confirmed personal data breach within 72 hours."],
    }),
    ("acceptable-use-policy", "Acceptable Use Policy", "policy", {
        "Company Systems": ["Company systems may be used for limited personal use that does not interfere with work.", "Installing unapproved software on company laptops is prohibited."],
        "Prohibited Activity": ["Accessing illegal content, mining cryptocurrency and sharing credentials are prohibited."],
        "Monitoring": ["The company may monitor network traffic and company-owned devices for security purposes."],
    }),
    ("byod-policy", "Bring Your Own Device Policy", "policy", {
        "Enrollment": ["Personal phones used for work email must be enrolled in mobile device management.", "Personal laptops may not store customer data locally."],
        "Security Requirements": ["Devices must use a screen lock with a PIN of at least 6 digits.", "Lost or stolen devices must be reported to IT within 4 hours."],
        "Stipend": ["Employees using a personal phone receive a monthly stipend of $40."],
    }),
    ("code-of-conduct", "Code of Conduct", "policy", {
        "Conflicts of Interest": ["Gifts valued over $100 from vendors must be reported to the Compliance Officer.", "Employees may not hold a financial interest in a competitor above 1 percent."],
        "Speaking Up": ["Retaliation against anyone who reports a concern in good faith is strictly prohibited.", "The compliance hotline is available 24 hours a day and accepts anonymous reports."],
    }),
    ("procurement-policy", "Procurement Policy", "policy", {
        "Purchasing Thresholds": ["Purchases under $2,500 may be made with a company card without competitive quotes.", "Purchases between $2,500 and $25,000 require at least 3 written quotes.", "Purchases over $25,000 require a formal request for proposal."],
        "Vendor Onboarding": ["New vendors must complete a security questionnaire before the first payment."],
        "Contract Signing": ["Only officers at Director level or above may sign contracts on behalf of the company."],
    }),
    ("travel-policy", "Business Travel Policy", "policy", {
        "Booking": ["All travel must be booked through the corporate travel portal at least 14 days before departure.", "Hotel stays are reimbursed up to $220 per night in major cities."],
        "Ground Transport": ["Rental cars must be mid-size or smaller unless more than 3 travelers share the vehicle."],
        "Cancellations": ["Unused tickets must be reported to the travel team within 5 business days."],
    }),
    ("employee-benefits-handbook", "Employee Benefits Handbook", "policy", {
        "Retirement": ["The company matches 401(k) contributions up to 4 percent of salary.", "Matching contributions vest after 3 years of service."],
        "Health Coverage": ["The company pays 80 percent of employee health insurance premiums.", "New employees are eligible for coverage on the first day of the month after their start date."],
        "Parental Leave": ["Primary caregivers receive 16 weeks of paid parental leave.", "Secondary caregivers receive 6 weeks of paid parental leave."],
    }),
    ("saas-agreement-acme-cloud", "SaaS Subscription Agreement with Acme Cloud Ltd.", "contract", {
        "Term and Renewal": ["The initial term is 24 months starting on January 1, 2024.", "The agreement renews automatically for successive 12 month terms."],
        "Fees": ["The subscription fee is $4,800 per month, invoiced monthly in advance.", "Invoices are payable within 30 days of receipt."],
        "Termination": ["Either party may terminate for convenience by giving 60 days written notice."],
        "Service Levels": ["Acme Cloud guarantees 99.9 percent monthly uptime.", "Service credits of 10 percent of monthly fees apply for each 0.1 percent below the guaranteed uptime."],
        "Limitation of Liability": ["Each party's total liability is capped at the fees paid in the 12 months before the claim."],
    }),
    ("vendor-agreement-bluepeak-2023", "Vendor Services Agreement with BluePeak Logistics (2023)", "contract", {
        "Term": ["The term is 36 months from the effective date of March 1, 2023."],
        "Fees and Payment": ["Fees are payable net 30 days from invoice date.", "Late payments accrue interest at 1 percent per month."],
        "Termination": ["Either party may terminate for convenience by giving 30 days written notice."],
        "Limitation of Liability": ["Total liability is capped at $250,000."],
    }),
    ("vendor-agreement-bluepeak-2025", "Vendor Services Agreement with BluePeak Logistics (2025 Renewal)", "contract", {
        "Term": ["The renewed term is 24 months from the effective date of March 1, 2026.", "This agreement replaces the 2023 Vendor Services Agreement."],
        "Fees and Payment": ["Fees are payable net 45 days from invoice date.", "Late payments accrue interest at 1.5 percent per month."],
        "Termination": ["Either party may terminate for convenience by giving 90 days written notice."],
        "Limitation of Liability": ["Total liability is capped at $500,000."],
    }),
    ("mutual-nda-orion-labs", "Mutual Non-Disclosure Agreement with Orion Labs", "contract", {
        "Term": ["The agreement remains in effect for 3 years from the effective date.", "Confidentiality obligations survive for 5 years after termination."],
        "Permitted Use": ["Confidential information may only be used to evaluate a potential business relationship."],
        "Return of Materials": ["Upon request, each party must return or destroy confidential materials within 15 days."],
        "Governing Law": ["This agreement is governed by the laws of the State of Delaware."],
    }),
    ("office-lease-agreement", "Commercial Office Lease Agreement", "contract", {
        "Term": ["The lease term is 60 months commencing on July 1, 2024."],
        "Rent": ["Base rent is $12,500 per month, due on the first day of each month.", "Base rent increases by 3 percent on each anniversary of the commencement date."],
        "Security Deposit": ["The security deposit equals 2 months of base rent.", "The deposit is returned within 30 days after the lease ends, less any lawful deductions."],
        "Early Termination": ["The tenant may terminate after month 36 by giving 180 days notice and paying a fee of 4 months of rent."],
    }),
    ("consulting-msa-helix-partners", "Master Consulting Services Agreement with Helix Partners", "contract", {
        "Payment": ["Helix Partners invoices monthly and payment is due net 45 days.", "Expenses over $1,000 require prior written approval."],
        "Intellectual Property": ["Work product created under a statement of work is assigned to Northwind upon payment.", "Helix retains ownership of its pre-existing tools and methods."],
        "Termination": ["Either party may terminate a statement of work with 30 days written notice."],
        "Insurance": ["Helix must maintain professional liability insurance of at least $2,000,000."],
    }),
    ("data-processing-agreement", "Data Processing Agreement", "contract", {
        "Breach Notification": ["The processor must notify the controller of a personal data breach within 48 hours of becoming aware.", "The notice must describe the nature of the breach and the data categories affected."],
        "Subprocessors": ["The processor may engage subprocessors only with 30 days prior written notice to the controller.", "The controller may object to a new subprocessor on reasonable data protection grounds."],
        "Audit": ["The controller may audit the processor once per year with 14 days notice."],
        "Data Return": ["Personal data must be deleted or returned within 60 days after the agreement ends."],
    }),
    ("privacy-policy", "Customer Privacy Policy", "policy", {
        "Data We Collect": ["We collect account details, usage data and support conversations."],
        "Retention": ["Customer account data is retained for 24 months after account closure.", "Support conversations are retained for 12 months."],
        "Your Rights": ["Customers may request access to or deletion of their personal data.", "We respond to privacy requests within 30 days."],
    }),
    ("terms-of-service", "Customer Terms of Service", "contract", {
        "Subscriptions": ["Subscriptions renew automatically unless canceled at least 7 days before the renewal date."],
        "Refunds": ["Customers may request a full refund within 30 days of the initial purchase.", "Refunds are not available for renewals."],
        "Acceptable Use": ["Customers may not resell the service without written permission."],
        "Limitation of Liability": ["Our total liability is limited to the amount paid in the 6 months before the claim."],
    }),
    ("support-sla", "Customer Support Service Level Agreement", "contract", {
        "Response Times": ["Priority 1 issues receive a first response within 1 hour, 24 hours a day.", "Priority 2 issues receive a first response within 4 business hours.", "Priority 3 issues receive a first response within 2 business days."],
        "Support Hours": ["Standard support is available Monday to Friday, 8 AM to 8 PM Eastern Time."],
        "Escalation": ["Unresolved Priority 1 issues are escalated to the engineering director after 4 hours."],
    }),
]


def build_text(doc_type_word, title, key):
    """Return list of (heading, [paragraphs]) with filler plus key facts."""
    sections = []
    names = list(STANDARD[:3]) + list(key.keys()) + list(STANDARD[3:])
    n = 0
    for i, name in enumerate(names):
        paras = []
        for p in range(7):
            sents = [FILLER[(i * 5 + p * 3 + k * 2 + n) % len(FILLER)] for k in range(3)]
            paras.append(" ".join(s.format(t=doc_type_word, org=ORG) for s in sents))
            n += 1
        if name in key:
            paras.insert(1, " ".join(key[name]))
        sections.append((name, paras))
    return sections


def write_pdf(path, title, sections):
    doc = pymupdf.open()
    lines = [("title", title), ("blank", ""), ("body", f"Issued by {ORG}"), ("blank", "")]
    for i, (name, paras) in enumerate(sections, 1):
        lines.append(("head", f"Section {i}. {name}"))
        for j, para in enumerate(paras, 1):
            wrapped = textwrap.wrap(f"{i}.{j}  {para}", 92)
            lines.extend(("body", w) for w in wrapped)
            lines.append(("blank", ""))
    page, y = None, 0
    for kind, text in lines:
        if page is None or y > 780:
            page = doc.new_page()
            y = 60
            page.insert_text((60, 825), f"{title} - page {len(doc)}", fontsize=8)
        size = {"title": 15, "head": 12}.get(kind, 10)
        font = "hebo" if kind in ("title", "head") else "helv"
        if text:
            page.insert_text((60, y), text, fontsize=size, fontname=font)
        y += size + 4
    doc.save(path)
    pages = len(doc)
    doc.close()
    return pages


rows = []
for file, title, dtype, key in DOCS:
    word = "agreement" if dtype == "contract" else "policy"
    pages = write_pdf(OUT / f"{file}.pdf", title, build_text(word, title, key))
    rows.append([f"{file}.pdf", title, dtype, pages, "generated by make_pdfs.py", "yes"])
    print(f"{file}.pdf: {pages} pages")

with open(OUT.parent / "docs_manifest.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "title", "type", "pages", "source", "synthetic"])
    w.writerows(rows)
print("wrote", len(rows), "pdfs + docs_manifest.csv")
