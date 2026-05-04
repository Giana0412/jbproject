# test_raw.py — team-a 루트에 만들어서 실행
import json
import zipfile
from io import BytesIO
with open("data/tech_data/raw/raw_tech_data.json", encoding="utf-8") as f:
    data = json.load(f)
# test_raw.py 에 추가해서 확인
with zipfile.ZipFile(BytesIO(content)) as zf:
    for f in zf.namelist():
        print(f, zf.getinfo(f).file_size)
text = data[0]["raw_text"]
print("=== 앞 500자 ===")
print(text[:500])
print("\n=== '사업의 내용' 존재 여부 ===")
print("사업의 내용" in text)
print("\n=== '삼성' 존재 여부 ===")
print("삼성" in text)
print("\n=== '반도체' 존재 여부 ===")
print("반도체" in text)