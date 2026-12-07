Câu b: endpoint sập và nhận trùng sự kiện

Endpoint của merchant sập (phía cổng thanh toán)
1. Thất bại nếu không nhận HTTP 2xx trong timeout (5-10 giây), hoặc nhận 5xx/lỗi kết nối.
2. Retry với exponential backoff + jitter: 1 phút, 5 phút, 30 phút, 2 giờ, 6 giờ... tối đa 24-72 giờ.
3. Gửi lại đúng payload cũ với cùng id sự kiện (chỉ đổi X-Webhook-Delivery-Attempt).
4. Hết số lần thử: đưa vào dead-letter queue, đánh dấu endpoint "unhealthy", cảnh báo merchant, cho phép replay thủ công.
5. Có thể tạm ngưng endpoint nếu lỗi liên tục quá lâu.

Merchant nhận cùng sự kiện hai lần
Webhook đảm bảo giao at-least-once, không phải exactly-once. Ví dụ: merchant xử lý xong nhưng phản hồi 200 bị mất,
server gửi lại. Merchant phải xử lý idempotent:
- Lưu id sự kiện đã xử lý; gặp lại thì trả 200 ngay và bỏ qua (không cộng tiền/giao hàng/gửi email lần hai).
- Ghi id và xử lý trong cùng một transaction, hoặc dùng UNIQUE constraint trên `event_id`.

Lưu ý thêm
- Trả 2xx nhanh, việc nặng đẩy sang queue để tránh timeout rồi bị gửi lại.
- Sự kiện có thể đến sai thứ tự (refunded trước paid): dùng created_at/previous_status hoặc gọi lại GET /payments/{id}.
- Giữ processed_events ít nhất bằng khoảng thời gian retry tối đa.
