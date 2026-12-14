# constant-time-audit

**静态揪出密码实现里的时序侧信道候选点——不调编译器、不跑机器码、零依赖。**

5 条规则扫描密钥分支、非常量时间查表、早退比较等模式，每条给出 `文件:行号` 与原始代码行。

## 安装

```bash
pip install "git+https://github.com/xuange-hu/constant-time-audit.git"
constant-time-audit --help  # 装完直接可用；不想装就用 python -m constant_time_audit
```

## 3 步跑通

```bash
printf 'int verify(unsigned char *key) {\n  if (key[0] == 0x01) return 1;\n  if (memcmp(tag, expected, 16) == 0) return 1;\n}\n' > /tmp/v.c
python -m constant_time_audit /tmp/v.c
python -m constant_time_audit /tmp/v.c --format json
python -m constant_time_audit /tmp/v.c --fail-on high   # CI 门禁
```

真实输出：

```
constant-time-audit: /tmp/v.c -> 3 finding(s)
  high   CTA001 /tmp/v.c:2 branch on secret-derived value :: 'if (key[0] == 0x01) return 1;'
  high   CTA002 /tmp/v.c:2 data-dependent branch over secret :: 'if (key[0] == 0x01) return 1;'
  high   CTA004 /tmp/v.c:3 early-exit comparison on authentication tag :: 'if (memcmp(tag, expected, 16) == 0) return 1;'
note: heuristic review candidates only: constant-time code may legitimately match these patterns, and non-constant code may evade them
total: 3 finding(s) across 1 file(s)
```

## 为什么不一样

- **诚实边界**：明确写"未命中 ≠ constant time"，从不把启发式结果包装成证明。
- **语言无关**：按行扫描，C/Rust/Go/Python 都能扫（不做 AST，换取零依赖与可读性）。
- **证据即代码行**：`snippet` 直接是命中行，审查者无需跳转。
- **门禁可控**：`--fail-on`，默认 none 不破坏现有流程。

## 验证

```bash
PYTHONPATH=src python -m pytest -q
```

## 扩展方向

- 用 `dudect`/`ct-verif` 做动态验证，静态结果作为采样优先级
- 加 C/AST 解析降低误报（区分 `if (pubflag)` 与 `if (keybit)`）
- 与 secgraph 打通：时序 finding 作为独立类别节点
