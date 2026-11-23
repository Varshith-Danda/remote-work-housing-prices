"""Check that every number stated in report/Team10_Rough_Draft.tex also appears in one of the three reports whose numbers
were already verified against the data (EDA, methodology, results) or in their generated tables.

    .venv/bin/python src/check_draft_numbers.py

The draft does not compute anything new; it summarizes the three reports, so a number missing from all of them is a typo
or an unsupported claim. Years, small counts and section numbers are skipped. Exits with an error if anything is missing.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "report"


def norm(s):
    s = s.replace("$-$", "-").replace("$+$", "+").replace("\\%", "%").replace("--", "~")
    s = re.sub(r"\\[a-zA-Z]+\{", " ", s)
    return s


draft = (R / "Team10_Rough_Draft.tex").read_text()
body = draft.split("\\begin{document}")[1].split("\\begin{thebibliography}")[0]
body = norm(re.sub(r"(?m)^\\tab\{.*$|\\label\{[^}]*\}|\\ref\{[^}]*\}|\\cite\{[^}]*\}|\\fig\{[^}]*\}", " ", body))
sources = "".join(norm(p.read_text()) for p in [R / "Team10_EDA.tex", R / "Team10_Methodology.tex", R / "Team10_Results.tex"])
sources += "".join(norm(p.read_text()) for p in (R / "tables").glob("*.tex"))
sources = sources.replace(",", "")          # 1,082 and 1082 both count

ok, missing = 0, []
for tok in sorted(set(re.findall(r"[-+]?\$?\d[\d,]*(?:\.\d+)?", body))):
    t = tok.replace("$", "")
    plain = t.lstrip("+-").replace(",", "")
    if re.fullmatch(r"20[0-2]\d|19\d\d", plain) or (plain.isdigit() and int(plain) <= 12):
        continue
    if t.replace(",", "") in sources or (t[0] not in "+-" and plain in sources):
        ok += 1
    else:
        missing.append(t)
print(f"numbers found in the verified reports: {ok}")
if missing:
    print("NOT FOUND (check by hand):", missing)
sys.exit(1 if missing else 0)
