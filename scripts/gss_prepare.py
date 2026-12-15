"""Task A, step 1: extract the GSS infidelity variables (EVSTRAY) from the official cumulative file.

Before running: download the GSS 1972-2024 cross-sectional cumulative data (Stata, release R3a,
file gss7224_r3a.dta) from https://gss.norc.org/get-the-data/stata and unzip it into
data/external/gss/ (this folder is not committed: the file is about 600 MB).

Run from the repository root:
    python scripts/gss_prepare.py

Outputs (numeric GSS codes, before translation):
    data/processed/gss_extract_full.csv      every ever-married respondent 1991+ who answered EVSTRAY yes/no
    data/processed/gss_extract_balanced.csv  per survey year, women randomly sampled down to the number of men (seed 42)
    docs/gss_codebook.txt                    numeric code -> official label for every extracted variable
    results/gss_extraction/report.md         counts, affair rates and missingness

Next step: python scripts/build_clean_gss.py
See docs/gss_extraction.md for every decision.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GSS_DIR = ROOT / "data/external/gss"
DATA = ROOT / "data/processed"
CODEBOOK = ROOT / "docs/gss_codebook.txt"
REPORT_DIR = ROOT / "results/gss_extraction"

# 想要的欄位。名稱是憑印象寫的,程式會檢查哪些不存在。
WANTED = [
    # 1. 必要欄位
    "evstray",             # 外遇題:1 是、2 否、3 從未結婚
    "sex", "year", "id",   # 性別、調查年份、受訪者編號
    "wtssps",              # 權重
    # 2. 不太會變的條件
    "age", "cohort",       # 年齡、出生年
    "race",                # 人種
    "educ", "degree",      # 受教年數、最高學歷
    "agewed",              # 初婚年齡
    "divorce",             # 是否離過婚
    "relig",               # 宗教
    # 3. 會變的條件
    "marital",             # 現在的婚姻狀態
    "hapmar",              # 婚姻快樂程度(只問目前已婚的人)
    "happy",               # 整體生活快樂程度
    "childs",              # 小孩數
    "attend",              # 上教堂頻率
    "realrinc",            # 個人收入(通膨調整)
    "prestg10",            # 職業聲望
    "wrkstat",             # 工作狀態
    # 4. 加分欄位
    "xmarsex",             # 覺得婚外性行為對不對
    "sprel",               # 配偶的宗教
    "spdeg",               # 配偶的最高學歷
]
FIRST_YEAR = 1991
SEED = 42


def find_dta():
    files = sorted(GSS_DIR.glob("*.dta"), key=lambda p: p.stat().st_size, reverse=True)
    if not files:
        raise SystemExit(f"No .dta file in {GSS_DIR}/. Download and unzip the GSS cumulative file first (see docstring).")
    print(f"使用檔案:{files[0]}({files[0].stat().st_size / 1e6:.0f} MB)")
    return files[0]


def main():
    path = find_dta()

    # 1. 先看檔案裡有哪些欄位
    with pd.read_stata(path, iterator=True) as reader:
        all_cols = list(reader.variable_labels().keys())
        var_labels = reader.variable_labels()
    lower = {c.lower(): c for c in all_cols}
    present = [lower[w] for w in WANTED if w in lower]
    missing = [w for w in WANTED if w not in lower]
    print(f"找到 {len(present)} 個欄位,缺少:{missing or '無'}")
    if "evstray" not in lower or "sex" not in lower or "year" not in lower:
        raise SystemExit("缺少 evstray、sex 或 year,無法繼續,請把上面的訊息貼給 Claude。")

    # 2. 讀數字版(代碼),特殊缺值(拒答、不適用等)會變成空值
    df = pd.read_stata(path, columns=present, convert_categoricals=False)
    df.columns = [c.lower() for c in df.columns]

    # 3. 讀文字版,做代碼對照表
    codebook_lines = []
    try:
        lab = pd.read_stata(path, columns=present, convert_categoricals=True)
        lab.columns = [c.lower() for c in lab.columns]
        for col in df.columns:
            pairs = (
                pd.DataFrame({"code": df[col], "label": lab[col].astype(str)})
                .dropna().drop_duplicates().sort_values("code")
            )
            codebook_lines.append(f"\n== {col}:{var_labels.get(lower[col], '')} ==")
            if len(pairs) <= 30 and (pairs["code"].astype(str) != pairs["label"]).any():
                for _, r in pairs.iterrows():
                    codebook_lines.append(f"  {r['code']:g} = {r['label']}")
            else:
                codebook_lines.append(f"  數值欄位,範圍 {df[col].min():g} 到 {df[col].max():g}")
        # 安全檢查:外遇題的 1 應該是 yes、2 應該是 no
        ev = dict(zip(df["evstray"], lab["evstray"].astype(str).str.lower()))
        if not (ev.get(1, "").startswith("yes") and ev.get(2, "").startswith("no")):
            print(f"警告:evstray 的代碼和預期不同:{ev},請把這行貼給 Claude,先不要用產生的檔案。")
    except ValueError as e:
        codebook_lines.append(f"讀不出文字標籤:{e}")
    CODEBOOK.write_text("\n".join(codebook_lines) + "\n", encoding="utf-8")

    # 4. 篩選:1991 年以後、外遇題答「是」或「否」
    n_raw = len(df)
    df = df[df["year"] >= FIRST_YEAR]
    n_year = len(df)
    df = df[df["evstray"].isin([1, 2])].copy()
    df["had_affair"] = (df["evstray"] == 1).astype(int)
    df = df[df["sex"].notna()]
    df.to_csv(DATA / "gss_extract_full.csv", index=False)

    # 5. 平衡版:每一年男女各抽一樣多
    parts = []
    for _, g in df.groupby("year"):
        n = g["sex"].value_counts().min()
        if g["sex"].nunique() < 2:
            continue
        for _, gs in g.groupby("sex"):
            parts.append(gs.sample(n=n, random_state=SEED))
    bal = pd.concat(parts).sort_values(["year", "sex"])
    bal.to_csv(DATA / "gss_extract_balanced.csv", index=False)

    # 6. 報告
    L = ["# GSS 整理報告(組員 A 產生)\n"]
    L.append(f"- 原始筆數:{n_raw}")
    L.append(f"- {FIRST_YEAR} 年以後:{n_year}")
    L.append(f"- 外遇題答「是」或「否」(完整版):{len(df)}")
    L.append(f"- 平衡版:{len(bal)}")
    L.append(f"- 缺少的欄位:{missing or '無'}")
    L.append(f"\n## 外遇率\n\n- 全體:{df['had_affair'].mean():.1%}")
    by_sex = df.groupby("sex")["had_affair"].agg(["size", "mean"])
    by_sex.columns = ["人數", "外遇率"]
    L.append("\n依性別(代碼意思看 gss_codebook.txt):\n\n```\n" + by_sex.round(3).to_string() + "\n```")
    by_year = df.pivot_table(index="year", columns="sex", values="had_affair", aggfunc="size")
    L.append("\n## 每年男女人數(完整版)\n\n```\n" + by_year.to_string() + "\n```")
    na = df.isna().mean().mul(100).round(1)
    L.append("\n## 各欄位缺值比例(%)\n\n```\n" + na.to_string() + "\n```")
    L.append("\n缺值多的欄位(例如 hapmar)通常是因為只問部分的人,不一定是資料有問題。")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print("\n".join(L))
    print("\n已存檔:data/processed/gss_extract_full.csv、data/processed/gss_extract_balanced.csv、docs/gss_codebook.txt、results/gss_extraction/report.md")


if __name__ == "__main__":
    main()
