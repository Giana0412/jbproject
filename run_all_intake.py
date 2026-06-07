import subprocess
import sys

COMPANIES = {
    "DB하이텍": "000990",
    "GST": "083450",
    "ISC": "024070",
    "LX세미콘": "108320",
    "SFA반도체": "036540",
    "가온칩스": "399720",
    "네패스": "330860",
    "넥스틴": "348210",
    "덕산네오룩스": "213420",
    "덕산테코피아": "317330",
    "동진쎄미켐": "005290",
    "두산테스나": "131970",
    "디티앤씨": "187220",
    "리노공업": "058470",
    "미코": "183300",
    "솔브레인": "036830",
    "앤씨앤": "092600",
    "어보브반도체": "102120",
    "에스티아이": "039440",
    "엘티씨": "170920",
    "원익IPS": "240810",
    "원익머트리얼즈": "104830",
    "월덱스": "101160",
    "유진테크": "240600",
    "이엔에프테크놀로지": "102710",
    "제주반도체": "080220",
    "코아시아": "045970",
    "테스": "048510",
    "텔레칩스": "054450",
    "티씨케이": "064760",
    "피에스케이": "031980",
    "한미반도체": "042700",
    "한솔케미칼": "014680",
}

env = {"PYTHONPATH": "src"}
import os
env.update(os.environ)

for company, stock in COMPANIES.items():
    print(f"\n{'='*40}")
    print(f"▶ {company} ({stock})")
    print('='*40)

    for module in [
        "src.data_intake.credit_collateral_intake.runner",
        "src.data_intake.facility_leasing_intake.runner",
        "src.data_intake.customer_contract_intake.runner",
    ]:
        subprocess.run([
            sys.executable, "-m", module,
            "--company-dir", company,
            "--company", company,
            "--stock", stock,
        ], env=env)

    subprocess.run([
        sys.executable, "-m", "src.data_intake.liquidity_intake.runner",
        "--company-dir", company,
        "--company", company,
        "--ticker", stock,
    ], env=env)

    print(f"✅ {company} 완료")

print("\n전체 완료!")
