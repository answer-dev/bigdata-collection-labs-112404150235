"""实验六：药品销售数据的四项pandas处理。原始文件不变。"""
import argparse
from contextlib import redirect_stdout
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent
COLUMNS = ["购药时间", "购买人编号", "商品编码", "商品名称", "销售数量", "应收金额", "实收金额"]


def find_input():
    """GitHub下载后可放入data目录，也可用--input指定任意路径。"""
    for path in [ROOT / "data/药品销售数据.csv", ROOT / "data/药品销售数据(2).csv",
                 Path("D:/cxdownload/药品销售数据(2).csv")]:
        if path.is_file():
            return path
    raise FileNotFoundError("请将课程CSV放入data目录，或用--input指定文件")


def read_and_clean(path, encoding):
    # 要求1：任一字段缺失则删除整行；此处不是删除重复记录。
    original = pd.read_csv(path, encoding=encoding)
    missing = [column for column in COLUMNS if column not in original.columns]
    if missing:
        raise ValueError("输入缺少列：" + "、".join(missing))
    clean = original.dropna().copy()
    if clean.empty:
        raise ValueError("删除缺失记录后没有可用数据")
    for column in ["销售数量", "应收金额", "实收金额"]:
        clean[column] = pd.to_numeric(clean[column], errors="raise")
        if not clean[column].map(math.isfinite).all():
            raise ValueError(column + "包含无穷大等非有限数值")
    if (clean["销售数量"] == 0).any() or (clean["应收金额"] == 0).any():
        raise ValueError("销售数量或应收金额为0，不能计算单价或折扣")
    return original, clean


def receipt_statistics(clean):
    # 要求2：所有统计都针对清洗后的实收金额，方差为样本方差。
    receipts = clean["实收金额"]
    if len(receipts) < 2:
        raise ValueError("样本方差至少需要两条有效记录")
    return pd.Series({
        "最大值": receipts.max(), "最小值": receipts.min(),
        "均值": receipts.mean(), "和": receipts.sum(),
        "方差（ddof=1）": receipts.var(ddof=1),
    }, name="数值")


def add_price_discount(clean):
    # 要求3：按任务提示使用apply、lambda和axis=1逐行计算。
    clean["单价"] = clean.apply(lambda row: row["应收金额"] / row["销售数量"], axis=1)
    clean["折扣"] = clean.apply(lambda row: row["实收金额"] / row["应收金额"], axis=1)
    return clean


def sales_by_product(clean):
    # 要求4：以商品名称分组；稳定排序使同销量记录的先后次序可复现。
    return (clean.groupby("商品名称", sort=True)["销售数量"].sum()
            .sort_values(ascending=False, kind="mergesort")
            .rename("总销量").reset_index())


def save_verified_csv(frame, path):
    temporary = path.with_suffix(".tmp.csv")
    frame.to_csv(temporary, index=False, encoding="utf-8-sig", float_format="%.15g")
    loaded = pd.read_csv(temporary, encoding="utf-8-sig")
    pd.testing.assert_frame_equal(frame.reset_index(drop=True), loaded,
                                  check_dtype=False, rtol=1e-12, atol=1e-10)
    temporary.replace(path)


def process(path, output, encoding):
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    original, clean = read_and_clean(path, encoding)
    print("实验六 数据处理")
    print("开始时间：", started)
    print("输入文件：", path)
    print("pandas版本：", pd.__version__)
    print("\n【要求1】读取、删除缺失记录、打印第一笔订单")
    print(f"原始记录：{len(original)}；删除：{len(original)-len(clean)}；保留：{len(clean)}")
    print(clean.iloc[0].to_string())

    print("\n【要求2】实收金额统计（方差ddof=1）")
    stats = receipt_statistics(clean)
    print(stats.to_string(float_format=lambda value: f"{value:.6f}"))
    enriched = add_price_discount(clean)
    print("\n【要求3】新增单价和折扣（前5条，折扣为比例）")
    preview = enriched[["商品名称", "销售数量", "应收金额", "实收金额", "单价", "折扣"]].head()
    print(preview.to_string(index=False, float_format=lambda value: f"{value:.6f}"))

    ranking = sales_by_product(enriched)
    print("\n【要求4】按商品名称汇总销量并降序排列（前10名）")
    print("分组商品数：", len(ranking))
    print(ranking.head(10).to_string(index=False))
    assert ranking["总销量"].is_monotonic_decreasing
    assert math.isclose(ranking["总销量"].sum(), enriched["销售数量"].sum(), abs_tol=1e-9)
    assert not enriched.isna().any().any()
    assert enriched[["单价", "折扣"]].map(math.isfinite).all().all()
    output.mkdir(parents=True, exist_ok=True)
    for frame, name in [(enriched, "cleaned_sales.csv"),
                        (stats.rename_axis("统计量").reset_index(), "receipt_statistics.csv"),
                        (ranking, "sales_by_product.csv")]:
        save_verified_csv(frame, output / name)
    summary = {
        "input_file": str(path), "input_sha256": sha256(path.read_bytes()).hexdigest(),
        "started_at": started, "finished_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "pandas_version": pd.__version__, "original_rows": len(original),
        "dropped_rows": len(original)-len(enriched), "cleaned_rows": len(enriched),
        "missing_by_column": {key:int(value) for key,value in original.isna().sum().items()},
        "output_columns": enriched.columns.tolist(), "product_count": len(ranking),
        "total_quantity": float(enriched["销售数量"].sum()),
        "receipt_statistics": {key:float(value) for key,value in stats.items()},
        "sample_variance_ddof": 1, "discount_definition": "实收金额/应收金额（比例）",
        "csv_roundtrip_verified": True, "group_total_verified": True,
    }
    (output / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n验证：三个CSV回读一致；分组总销量一致；无缺失值或无穷大")
    print("输出目录：", output)
    print("完成时间：", summary["finished_at"])


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            stream.write(text)

    def flush(self):
        for stream in self.streams:
            stream.flush()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="课程原始CSV路径")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    parser.add_argument("--encoding", default="utf-8-sig")
    args = parser.parse_args()
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)
    with (evidence / "run_log.txt").open("w", encoding="utf-8") as log:
        with redirect_stdout(Tee(sys.stdout, log)):
            try:
                path = args.input.resolve() if args.input else find_input().resolve()
                process(path, args.output.resolve(), args.encoding)
            except (OSError, ValueError, AssertionError) as error:
                print("处理失败：", error)
                raise SystemExit(2) from error


if __name__ == "__main__":
    main()
