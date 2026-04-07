"""
Excel 批量导入脚本
用法：
    # 导入单个文件
    python import_excel.py 医疗词汇.xlsx

    # 导入整个目录下所有 .xlsx 文件
    python import_excel.py ./data/

依赖（首次运行前安装）：
    pip install pandas openpyxl pymysql python-dotenv
"""

import os
import sys
import math
import datetime
import argparse
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv

# ===== 领域映射（与后端保持一致）=====
DOMAIN_MAP = {
    "医疗":  "01", "制造业": "02", "能源": "03",
    "法律":  "04", "国际":   "05", "教育": "06",
    "金融":  "07", "科技":   "08", "汽车": "09",
    "体育":  "10", "游戏":   "11",
}

BATCH_SIZE = 500   # 每批插入行数，可按需调整


# ===== 数据库连接 =====
def get_connection():
    env_path = Path(__file__).parent / ".env"
    load_dotenv(env_path)
    return pymysql.connect(
        host     = os.getenv("DB_HOST", "localhost"),
        port     = int(os.getenv("DB_PORT", 3306)),
        user     = os.getenv("DB_USER", "vocab_user"),
        password = os.getenv("DB_PASSWORD", "VocabPass2026!"),
        database = os.getenv("DB_NAME", "vocabulary_db"),
        charset  = "utf8mb4",
        autocommit = False,
    )


# ===== 从文件名提取领域 =====
def detect_domain(filename: str) -> tuple[str, str]:
    """返回 (domain_name, domain_code)，未匹配则抛出异常。"""
    stem = Path(filename).stem  # 去掉扩展名
    for name, code in DOMAIN_MAP.items():
        if name in stem:
            return name, code
    raise ValueError(
        f"文件名 '{filename}' 中未找到已知领域关键词。\n"
        f"请在文件名中包含以下之一：{list(DOMAIN_MAP.keys())}"
    )


# ===== 获取当前最大序号（批量模式，只查一次）=====
def get_max_id(cursor, domain_code: str, year: int) -> int:
    yy = year % 100
    code = int(domain_code)
    range_min = yy * 100_000_000 + code * 1_000_000 + 1
    range_max = yy * 100_000_000 + code * 1_000_000 + 999_999
    cursor.execute(
        "SELECT COALESCE(MAX(id), %s - 1) FROM vocabulary WHERE id BETWEEN %s AND %s",
        (range_min, range_min, range_max)
    )
    return cursor.fetchone()[0]


# ===== 导入单个 Excel 文件 =====
def import_file(filepath: str, conn) -> int:
    filepath = Path(filepath)
    domain_name, domain_code = detect_domain(filepath.name)
    print(f"\n>>> 正在导入: {filepath.name}  →  领域: {domain_name}({domain_code})")

    # 读取 Excel（合并所有 sheet）
    sheets = pd.read_excel(filepath, sheet_name=None, dtype=str)
    frames = []
    for sheet_name, frame in sheets.items():
        frame.columns = frame.columns.str.strip().str.lower()
        frames.append(frame)
    df = pd.concat(frames, ignore_index=True)

    # 检查必要列
    lang_cols = ["en", "ar", "es", "ja", "zh"]
    missing = [c for c in lang_cols if c not in df.columns]
    if missing:
        print(f"  [警告] 缺少列：{missing}，对应字段将写入 NULL")

    # 处理 date 列
    today = datetime.date.today().isoformat()
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        df["date"] = df["date"].fillna(today)
    else:
        df["date"] = today

    # 去掉全空行
    df = df.dropna(how="all", subset=[c for c in lang_cols if c in df.columns])
    total_rows = len(df)
    if total_rows == 0:
        print("  [跳过] 无有效数据行")
        return 0

    # 按 date 中的年份分组，分别生成 ID（支持跨年数据）
    df["_year"] = pd.to_datetime(df["date"], errors="coerce").dt.year.fillna(
        datetime.date.today().year
    ).astype(int)

    inserted = 0
    cursor = conn.cursor()

    for year, group in df.groupby("_year"):
        current_max = get_max_id(cursor, domain_code, year)
        yy = year % 100
        code_int = int(domain_code)
        range_max = yy * 100_000_000 + code_int * 1_000_000 + 999_999

        rows_needed = len(group)
        if current_max + rows_needed > range_max:
            raise ValueError(
                f"领域 {domain_name} 在 {year} 年的剩余 ID 不足 "
                f"（还剩 {range_max - current_max} 个，需要 {rows_needed} 个）"
            )

        # 构建插入数据
        records = []
        for i, (_, row) in enumerate(group.iterrows()):
            new_id = current_max + 1 + i
            records.append((
                new_id,
                domain_name,
                domain_code,
                _val(row, "en"),
                _val(row, "ar"),
                _val(row, "es"),
                _val(row, "ja"),
                _val(row, "zh"),
                row["date"],
            ))

        # 分批插入
        sql = """
            INSERT INTO vocabulary (id, domain, domain_code, en, ar, es, ja, zh, date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        batches = math.ceil(len(records) / BATCH_SIZE)
        for b in range(batches):
            batch = records[b * BATCH_SIZE : (b + 1) * BATCH_SIZE]
            cursor.executemany(sql, batch)
            conn.commit()
            inserted += len(batch)
            pct = inserted / total_rows * 100
            print(f"  进度: {inserted}/{total_rows} ({pct:.1f}%)", end="\r")

    cursor.close()
    print(f"  完成: 成功插入 {inserted} 条记录{'':20}")
    return inserted


def _val(row, col):
    """从行中取值，空字符串或 NaN 返回 None。"""
    if col not in row.index:
        return None
    v = row[col]
    if pd.isna(v) or str(v).strip() == "":
        return None
    return str(v).strip()


# ===== 主入口 =====
def main():
    parser = argparse.ArgumentParser(description="Excel 批量导入词汇数据库")
    parser.add_argument("path", help="Excel 文件路径 或 包含 .xlsx 文件的目录")
    args = parser.parse_args()

    target = Path(args.path)
    if target.is_dir():
        files = sorted(target.glob("*.xlsx"))
        if not files:
            print(f"目录 {target} 中没有找到 .xlsx 文件")
            sys.exit(1)
    elif target.is_file():
        files = [target]
    else:
        print(f"路径不存在: {target}")
        sys.exit(1)

    print(f"共找到 {len(files)} 个文件，开始导入...")

    try:
        conn = get_connection()
    except Exception as e:
        print(f"数据库连接失败: {e}")
        sys.exit(1)

    total_inserted = 0
    errors = []

    for f in files:
        try:
            total_inserted += import_file(str(f), conn)
        except Exception as e:
            print(f"\n  [错误] {f.name}: {e}")
            errors.append((f.name, str(e)))

    conn.close()

    print(f"\n{'='*50}")
    print(f"导入完成：共插入 {total_inserted} 条记录")
    if errors:
        print(f"失败文件（{len(errors)} 个）：")
        for name, err in errors:
            print(f"  - {name}: {err}")


if __name__ == "__main__":
    main()
