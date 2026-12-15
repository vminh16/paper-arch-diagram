---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Tôi cần hình kiến trúc detector một tầng kiểu YOLO cho paper, xuất file PowerPoint chỉnh sửa được: ảnh đầu vào 640×640 → backbone CSPDarknet 4 stage (vẽ feature map dạng khối 3D nhỏ dần, ghi C2–C5) → neck FPN + PAN tạo P3, P4, P5 (có Upsample, Concat, CSP block, Downsample) → 3 decoupled head, mỗi head tách 2 nhánh Cls và Reg. Phong cách giống các paper detector nhẹ: khối xanh nhạt góc vuông, head màu cam, khung neck viền xanh lá nét đứt, chú thích rõ ràng. Cỡ hình hai cột.
