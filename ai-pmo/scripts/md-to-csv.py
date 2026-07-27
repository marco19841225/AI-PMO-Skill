#!/usr/bin/env python3
"""将 SDLC 测试用例 markdown 表格转为 CSV，供 lark-cli drive +import 使用。

用法：python3 md-to-csv.py <输入.md> <输出.csv>
"""
import csv, re, sys

if len(sys.argv) != 3:
    print("用法: python3 md-to-csv.py <输入.md> <输出.csv>", file=sys.stderr)
    sys.exit(1)

input_path, output_path = sys.argv[1], sys.argv[2]

with open(input_path, 'r') as f:
    content = f.read()

# 解析 **TC-xxx** / **TC-Rxxx** 块
tcs = re.split(r'\*\*(TC-R?\d+)\*\*', content)
header_row = ['编号', '模块', '功能', '测试点', '测试步骤', '预期结果', '优先级']

rows = []
for i in range(1, len(tcs), 2):
    tc_id = tcs[i]
    row = {'编号': tc_id}
    kv_pattern = r'\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|'
    for m in re.finditer(kv_pattern, tcs[i+1]):
        key = m.group(1).strip()
        value = re.sub(r'<br\s*/?>', '; ', m.group(2).strip())
        if key in header_row:
            row[key] = value
    rows.append(row)

with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=header_row)
    writer.writeheader()
    for r in rows:
        writer.writerow(r)

print(f'行数: {len(rows)}')
