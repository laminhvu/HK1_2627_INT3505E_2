Phân tích API công khai: GitHub REST API

API: https://api.github.com   Tài liệu: https://docs.github.com/rest

Các pattern

Pattern                    Ví dụ                                                         Vì sao hợp lý
Resource URL lồng nhau     GET, POST /repos/:owner/:repo/issues                          Danh từ ở URL, ngữ cảnh cha rõ ràng
HTTP method đúng nghĩa     GET đọc, POST tạo 201, PATCH sửa, DELETE xóa 204              Client đoán được hành vi, DELETE idempotent
Phân trang                 ?per_page=30&page=2, header Link rel=next                     Không trả cả danh sách một lần
Rate limiting minh bạch    X-RateLimit-Limit, Remaining, Reset                           Client tự điều tiết, tránh bị chặn
Conditional request        ETag và If-None-Match trả 304                                 Tiết kiệm băng thông và hạn mức
Versioning qua header      X-GitHub-Api-Version                                          URL ổn định, đổi phiên bản không vỡ link
Webhook an toàn            X-Hub-Signature-256 HMAC, X-GitHub-Delivery id mỗi lần gửi    Xác thực nguồn gửi, chống xử lý trùng

Anti-pattern: động từ trong URL, kiểu RPC trá hình

PUT /repos/:owner/:repo/pulls/:n/merge
POST /repos/:owner/:repo/actions/runs/:id/cancel

Vấn đề: URL chứa hành động merge, cancel thay vì danh từ tài nguyên, đi ngược nguyên tắc danh từ ở URL, động từ là HTTP method.

Thiết kế lại: coi mỗi lần merge là một tài nguyên, ví dụ POST /pulls/:n/merges, hoặc đổi trạng thái bằng PATCH /runs/:id với status là cancelled.
