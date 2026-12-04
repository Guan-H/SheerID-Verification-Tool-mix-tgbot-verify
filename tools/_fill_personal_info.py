"""Fill SheerID collectStudentPersonalInfo for one verificationId.

Derives the order-locked identity (data/docs/<vid>/identity.json), builds the
exact same request body one/sheerid_verifier.py uses, POSTs it and prints the
server response verbatim.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.make_pack_for_order import load_or_create  # noqa: E402

VID = sys.argv[1] if len(sys.argv) > 1 else "6b0fd42b44c1951d3fc774b7"
SCHOOL_ID = sys.argv[2] if len(sys.argv) > 2 else "2565"
BASE = "https://services.sheerid.com"
PROGRAM_ID = "67c8c14f5f17a83b745e3f82"

from one import config  # noqa: E402

ident = load_or_create(VID, "psu")
school = config.SCHOOLS[SCHOOL_ID]

body = {
    "firstName": ident["first"],
    "lastName": ident["last"],
    "birthDate": ident["birth_date"],
    "email": ident["email"],
    "phoneNumber": "",
    "country": "US",
    "organization": {
        "id": int(SCHOOL_ID),
        "idExtended": school["idExtended"],
        "name": school["name"],
    },
    "deviceFingerprintHash": "abdbbbc3869fac7d83d0d56e5e5efa4c",
    "locale": "en-US",
    "metadata": {
        "marketConsentValue": False,
        "refererUrl": f"{BASE}/verify/{PROGRAM_ID}/?verificationId={VID}",
        "verificationId": VID,
        "flags": '{"collect-info-step-email-first":"default","doc-upload-considerations":"default","doc-upload-may24":"default","doc-upload-redesign-use-legacy-message-keys":false,"docUpload-assertion-checklist":"default","font-size":"default","include-cvec-field-france-student":"not-labeled-optional"}',
        "submissionOptIn": "By submitting the personal information above, I acknowledge that my personal information is being collected under the privacy policy of the business from which I am seeking a discount",
    },
}

out = ROOT / "data" / "docs" / VID
out.mkdir(parents=True, exist_ok=True)
(out / "collect_personal_info_request.json").write_text(
    json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")

req = urllib.request.Request(
    f"{BASE}/rest/v2/verification/{VID}/step/collectStudentPersonalInfo",
    data=json.dumps(body).encode(),
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": BASE,
        "Referer": f"{BASE}/verify/{PROGRAM_ID}/?verificationId={VID}",
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"),
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=45) as r:
        raw = r.read().decode("utf-8", "replace")
        print("HTTP", r.status)
        print(raw[:4000])
        (out / "collect_personal_info_response.json").write_text(raw, encoding="utf-8")
except urllib.error.HTTPError as e:
    raw = e.read().decode("utf-8", "replace")
    print("HTTP", e.code)
    print(raw[:4000])
    (out / "collect_personal_info_response.json").write_text(raw, encoding="utf-8")
    sys.exit(1)
