"""Task A, step 2: translate the GSS extract into the project files with Chinese category labels.

Run from the repository root, after scripts/gss_prepare.py:
    python scripts/build_clean_gss.py

Inputs:  data/processed/gss_extract_full.csv, data/processed/gss_extract_balanced.csv
Outputs: data/raw/gss_clean_full.csv, data/processed/gss_clean_balanced.csv (UTF-8 with BOM, opens in Excel)

Re-running reproduces the committed files byte for byte. Every recode is listed in docs/gss_extraction.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data/processed"
RAW = ROOT / "data/raw"


def clean(raw: pd.DataFrame, income_cuts=None, prestige_cuts=None):
    d = raw.copy()
    d = d[d["marital"] != 5]  # 外遇題只問結過婚的人;唯一一筆「從未結婚」視為錯誤刪掉

    out = pd.DataFrame({"id": d["id"], "year": d["year"], "weight": d["wtssps"]})
    out["had_affair"] = d["had_affair"]

    # 年代
    out["era"] = pd.cut(d["year"], [1990, 1999, 2009, 2030],
                        labels=["1990年代", "2000年代", "2010年後"])

    # 人口條件(不太會變)
    out["sex"] = d["sex"].map({1: "男", 2: "女"})
    out["age"] = d["age"]
    out["age_group"] = pd.cut(d["age"], [0, 29, 39, 49, 59, 200],
                              labels=["29歲以下", "30-39歲", "40-49歲", "50-59歲", "60歲以上"])
    out["cohort_group"] = pd.cut(d["cohort"], [0, 1929, 1939, 1949, 1959, 1969, 1979, 2100],
                                 labels=["1930前出生", "1930年代出生", "1940年代出生", "1950年代出生",
                                         "1960年代出生", "1970年代出生", "1980後出生"])
    out["race"] = d["race"].map({1: "白人", 2: "黑人", 3: "其他"})
    out["education_3"] = d["degree"].map({0: "高中以下", 1: "高中以下", 2: "大學",
                                          3: "大學", 4: "研究所"})
    out["religion"] = d["relig"].map({1: "基督新教", 2: "天主教", 4: "無宗教"})
    out.loc[d["relig"].notna() & out["religion"].isna(), "religion"] = "其他宗教"

    # 離過婚或分居過:目前離婚或分居的人沒被問,直接算「是」
    ever_div = d["divorce"].map({1: "是", 2: "否"})
    ever_div[d["marital"].isin([3, 4])] = "是"
    out["ever_divorced"] = ever_div

    # 會變的條件
    out["marital_now"] = d["marital"].map({1: "已婚", 2: "喪偶", 3: "離婚", 4: "分居"})
    out["marriage_happiness"] = d["hapmar"].map({1: "很快樂", 2: "還算快樂", 3: "不太快樂"})
    out["life_happiness"] = d["happy"].map({1: "很快樂", 2: "還算快樂", 3: "不太快樂"})
    out["has_children"] = d["childs"].map(lambda x: pd.NA if pd.isna(x) else ("有" if x > 0 else "沒有"))
    out["children_3"] = pd.cut(d["childs"], [-1, 0, 2, 100], labels=["沒有", "1到2個", "3個以上"])
    out["religiosity_3"] = pd.cut(d["attend"], [-1, 2, 5, 8],
                                  labels=["低(幾乎不去教堂)", "中(偶爾去)", "高(幾乎每週去)"])
    out["work_status"] = d["wrkstat"].map({1: "全職", 3: "全職", 2: "兼職", 4: "失業",
                                           5: "退休", 7: "持家", 6: "其他", 8: "其他"})

    # 收入、職業聲望分三等份。切點用完整版算,平衡版沿用同一組切點
    if income_cuts is None:
        income_cuts = d["realrinc"].quantile([1 / 3, 2 / 3]).tolist()
    if prestige_cuts is None:
        prestige_cuts = d["prestg10"].quantile([1 / 3, 2 / 3]).tolist()
    inc = pd.cut(d["realrinc"], [-1, *income_cuts, float("inf")], labels=["低", "中", "高"])
    out["income_3"] = inc.astype("object").fillna("無收入或未回答")
    pre = pd.cut(d["prestg10"], [-1, *prestige_cuts, float("inf")], labels=["低", "中", "高"])
    out["prestige_3"] = pre

    # 加分欄位
    out["attitude"] = d["xmarsex"].map({1: "總是錯", 2: "幾乎總是錯", 3: "有時錯", 4: "完全沒錯"})
    both_rel = d["relig"].notna() & d["sprel"].notna()
    out["same_religion"] = pd.NA
    out.loc[both_rel, "same_religion"] = (d.loc[both_rel, "relig"] == d.loc[both_rel, "sprel"]).map(
        {True: "相同", False: "不同"})
    both_deg = d["degree"].notna() & d["spdeg"].notna()
    gap = d.loc[both_deg, "spdeg"] - d.loc[both_deg, "degree"]
    out["spouse_edu_gap"] = pd.NA
    out.loc[both_deg, "spouse_edu_gap"] = gap.map(lambda g: "配偶較高" if g > 0 else ("相同" if g == 0 else "配偶較低"))

    return out, income_cuts, prestige_cuts


def main():
    full_raw = pd.read_csv(PROCESSED / "gss_extract_full.csv")
    bal_raw = pd.read_csv(PROCESSED / "gss_extract_balanced.csv")

    full, inc_cuts, pre_cuts = clean(full_raw)
    bal, _, _ = clean(bal_raw, inc_cuts, pre_cuts)

    full.to_csv(RAW / "gss_clean_full.csv", index=False, encoding="utf-8-sig")
    bal.to_csv(PROCESSED / "gss_clean_balanced.csv", index=False, encoding="utf-8-sig")

    print(f"完整版:{full.shape[0]} 筆 × {full.shape[1]} 欄")
    print(f"平衡版:{bal.shape[0]} 筆 × {bal.shape[1]} 欄")
    print(f"收入切點(1986 年幣值):{[round(x) for x in inc_cuts]}")
    print(f"職業聲望切點:{[round(x, 1) for x in pre_cuts]}")
    print("\n各欄位缺值比例(%):")
    print(full.isna().mean().mul(100).round(1).to_string())
    print("\n已存檔:data/raw/gss_clean_full.csv、data/processed/gss_clean_balanced.csv")


if __name__ == "__main__":
    main()
