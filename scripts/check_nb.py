import nbformat
from pathlib import Path

NB = Path(r"C:\Users\jiaming zheng\WorkBuddy\2026-12-13-00-42-55\第一题\第一题-企业经营分析.ipynb")
nb = nbformat.read(NB, as_version=4)

err = 0
for i, c in enumerate(nb.cells):
    if c.cell_type != "code":
        continue
    for o in c.outputs:
        if o.get("output_type") == "error":
            err += 1
            print(f"[cell {i}] {o.get('ename')}: {o.get('evalue')}")
print("错误输出数:", err)
print("总单元数:", len(nb.cells))
print("代码单元:", sum(1 for c in nb.cells if c.cell_type == "code"))
print("markdown 单元:", sum(1 for c in nb.cells if c.cell_type == "markdown"))
print("有输出的代码单元:", sum(1 for c in nb.cells if c.cell_type == "code" and c.outputs))

# 抽查关键输出
for i, c in enumerate(nb.cells):
    if c.cell_type != "code":
        continue
    src = c.source.strip().splitlines()
    head = src[1] if len(src) > 1 else (src[0] if src else "")
    if "第 3 小题第七步" in c.source or "第 4 小题第四步" in c.source:
        print("=" * 80)
        print(f"cell {i}: {head}")
        for o in c.outputs:
            if o.get("output_type") == "stream":
                print(o.get("text")[:2500])
