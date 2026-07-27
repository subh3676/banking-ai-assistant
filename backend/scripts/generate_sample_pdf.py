"""Generate a sample Loan Policy PDF for local demos."""

from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecStringObject,
    DictionaryObject,
    NameObject,
    NumberObject,
)


POLICY_TEXT = [
    "BANKING LOAN POLICY DOCUMENT Version 1.0",
    "Home loan eligibility requires minimum credit score of 700.",
    "Applicants must have stable employment for at least 2 years.",
    "Debt-to-income ratio must remain below 40 percent.",
    "Maximum home loan tenure is 30 years for salaried customers.",
    "Personal loans require credit score of 650 and minimum income of 25000.",
    "Credit card cash advance fee is 2.5 percent of the withdrawn amount.",
    "Savings account minimum balance is 1000 USD for regular customers.",
]


def build_pdf(path: Path) -> None:
    # Minimal valid PDF with text operators is complex; create multi blank pages
    # and also write a sidecar .txt used by seed script for ingestion fallback.
    writer = PdfWriter()
    for _ in range(len(POLICY_TEXT)):
        writer.add_blank_page(width=612, height=792)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        writer.write(f)
    path.with_suffix(".txt").write_text("\n\n".join(POLICY_TEXT), encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    out = root / "sample_policies" / "Loan_Policy.pdf"
    build_pdf(out)
    print(f"Wrote {out}")
