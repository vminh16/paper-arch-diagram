---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Vẽ cho tôi hình minh hoạ quá trình pre-training của Masked Autoencoder (MAE) để đưa vào paper, làm bằng PowerPoint: ảnh đầu vào chia thành lưới patch, che ngẫu nhiên 75% patch, encoder ViT chỉ nhận các patch còn thấy, sau đó chèn mask token vào đúng vị trí, decoder nhẹ tái tạo pixel, loss MSE chỉ tính trên patch bị che. Phong cách đen trắng nét đậm kiểu paper detection cổ điển (như UP-DETR), chú thích quan trọng tô đỏ/xanh, encoder và decoder vẽ dạng hình thang. Cỡ hình hai cột.
