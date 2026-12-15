---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Vẽ giúp tôi hình kiến trúc cho paper bằng PowerPoint: một mô hình lai Mamba–Attention. Bên trái là stack N× lớp: mỗi lớp gồm RMSNorm → Mamba2 mixer → cộng residual, rồi RMSNorm → MoE (router top-2, 8 routed experts + 1 shared expert) → cộng residual; cứ 4 lớp thì có 1 lớp thay Mamba2 bằng Grouped-Query Attention. Bên phải là khung zoom vào khối Mamba2: in_proj, Conv1d, SiLU, SSM (A, B, C, Δ), nhánh gate nhân ⊗ với SiLU, RMSNorm, out_proj. Phối màu pastel nhẹ nhàng như các paper LLM gần đây (kiểu Kimi), cỡ hình hai cột.
