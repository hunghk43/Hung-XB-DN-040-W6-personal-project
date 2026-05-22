# Reflections — costctl W6 Side Challenge

## 1. Multi-account: Nếu chạy costctl trên 100 AWS accounts

Để chạy `costctl` trên 100 accounts, cần dùng **cross-account IAM roles** — mỗi account có một role `CostCtlReadRole` với trust policy cho account trung tâm. Script sẽ loop qua danh sách account IDs, `sts.assume_role()` từng cái, tạo boto3 session tạm thời, rồi chạy các command. Output gom vào CSV per account. Thay vì chạy tuần tự, dùng `concurrent.futures.ThreadPoolExecutor` để parallelize — 100 accounts có thể xong trong vài phút thay vì hàng giờ.

## 2. `idle` vs Trusted Advisor: Khi nào tin cái nào hơn?

`idle` (24h window) phù hợp hơn khi cần **phản ứng nhanh** — ví dụ sau một đợt load test xong, instance không còn traffic, muốn terminate ngay trong ngày. Trusted Advisor (14 ngày) đáng tin hơn cho **quyết định dài hạn** — một instance có thể idle 24h nhưng vẫn có spike hàng tuần (batch job chạy cuối tuần). Dùng TA để identify candidates, dùng `idle` để confirm trước khi terminate.

## 3. `clean --apply` blast radius: Giới hạn thiệt hại

Nếu vô tình chạy `clean --tag Environment=dev --apply` trên shared account, những thứ muốn có sẵn: (1) **Tag-based resource groups** với ownership rõ ràng — tag `Team=` để phân biệt resources của từng team; (2) **SCP (Service Control Policy)** ở Organization level chặn terminate nếu thiếu tag `protected=true`; (3) **Require MFA** cho destructive API calls; (4) **CloudTrail + EventBridge alert** gửi Slack ngay khi có bulk terminate. Quan trọng nhất: `clean` nên require thêm flag `--confirm-tag <tag>` để user phải type lại tag value — tránh fat-finger.

## 4. AI assistance: Tỷ lệ code từ AI

Khoảng 80% code được generate từ AI (Claude) và dùng gần như nguyên vẹn — chủ yếu là boilerplate boto3 calls và pagination loops. Phần chủ động sửa: error handling cho edge cases (S3 bucket không có tagging config, RDS cần ARN thay vì ID), output formatting để match expected format trong tests, và logic merge tags cho `_tag_s3` (put_bucket_tagging replace toàn bộ nên phải get-merge-put). AI không tự biết những gotcha này — phải đọc docstring và boto3 docs để catch.

## 5. W7 carry-over: Giữ command nào?

Giữ: `list`, `cost`, `tag` — ba command này có giá trị thực trong multi-account setup, đặc biệt `cost` khi group by tag để track spending per team/project. Cân nhắc: `idle` — logic 24h CPU quá đơn giản cho production, cần thêm network I/O và disk metrics. Drop hoặc redesign: `terminate` và `clean` — quá nguy hiểm khi chạy ở scale, nên replace bằng workflow có approval step (ví dụ tạo Jira ticket hoặc Slack approval bot thay vì terminate trực tiếp).
