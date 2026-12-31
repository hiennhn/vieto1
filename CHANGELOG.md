# Lịch sử phiên bản

## 1.20.0 — 31/12/2026 | Narrative Craft & Causal Depth

- Bổ sung hướng dẫn đối chiếu, đối lặp, ngoại lệ, sức ép có nguyên nhân và nhân quả xuyên chương.
- Mở rộng rà điểm nhìn, không gian, ngôn ngữ, nhịp, chủ đề; giữ các cổng kỹ thuật 1.19.1.
- Tách sở thích tác giả khỏi quy tắc chung.
- Giữ nguyên schema 5 và các script, chạy lại 151 ca unittest đạt. Các thử nghiệm ngắn không thay thế đánh giá văn học trên chương hoàn chỉnh.

## 1.19.1 — 31/12/2026

- Ràng buộc không lược hoặc tóm gọn mọi lời nói nghe được đang diễn ra trong cảnh, bao gồm trao đổi phụ, lời dặn và phần kết.
- Rà trực tiếp toàn văn, giữ ngoại lệ ngoài cảnh, điểm nhìn không nghe được, yêu cầu lược rõ của tác giả và lược cảnh an toàn; không lấy chống lặp hoặc nhịp độ làm lý do lược thoại.
- Mở rộng bộ dò ứng viên lời gián tiếp; schema 5 yêu cầu speech_disposition hợp lệ cho ứng viên còn giữ. Không thay thế đánh giá ngữ nghĩa bằng regex.
- 151 ca unittest kỹ thuật đạt, giữ nguyên ngưỡng độ dài và tỷ lệ từng khối.

## 1.19.0 — 31/12/2026

- Nâng cấp NR/ND: nhận diện diễn biến trọng tâm cần triển khai, phân bố dung lượng theo ý nghĩa và kiểm bằng chứng tiến trình thay vì tóm lược.
- Nâng cấp AT: lập hợp đồng ý định `plan.json` trước khi viết; sổ rà schema 5 gắn hash hợp đồng và bản thảo, đối chiếu đầy đủ các yêu cầu và phân loại ban đầu.
- Character Voice & Agency: kiểm giọng, tri thức, mục đích, phản ứng, hành động và giới hạn riêng của nhân vật; không ép xung đột trái tính cách.
- Redundancy: so sánh dấu vân tay cấu trúc cảnh, chức năng tương tác và mô típ trước đó có nguồn thật; phân biệt lặp vô nghĩa với lặp có dụng ý.
- Thống nhất một quy trình thực thi, bổ sung 25 tình huống hồi quy ngữ nghĩa. 142 ca unittest kỹ thuật và hai cảnh thử đã qua cổng kiểm định; kết quả kỹ thuật không bảo đảm chất lượng văn học.
- Giữ sàn 3.000 đơn vị cách trắng/chương hoàn chỉnh, tỷ lệ dưới 8% từng khối và quy tắc tách thoại. Schema 4 trở về trước không còn hợp lệ.

## 1.18.0 — 27/12/2026

- Tăng sàn độ dài chương hoàn chỉnh lên 3.000 đơn vị cách trắng, không áp cho cảnh và đoạn lẻ.
- Bổ sung nhất quán giọng xuyên chương, xưng hô theo cặp giao tiếp và căn cứ nguồn.
- Schema 4 kiểm mức bao phủ lượt thoại và trích dẫn đối chiếu trên bản cuối.

## 1.17.1

- Rà từng cảnh theo trải nghiệm của người đọc. Bổ sung các ca AT15–AT21 về tâm lý, tính cách, chuyển biến và bối cảnh.
- Sổ rà chuyển sang schema 3. Bộ kiểm tra đối chiếu trích dẫn với đoạn gốc và kiểm tra bằng chứng cho từng đơn vị diễn biến.
- Phân biệt ghi chú trạng thái cuối chương với đoạn văn in nghiêng trong truyện.

## 1.17.0

- Vieto1 phân biệt ý định của tác giả với điều nhân vật biết và chuyển yêu cầu thành diễn biến. Các ca AT01–AT14 kiểm tra nguyên tắc này.
- Quy trình kiểm định ưu tiên chạy công cụ thực tế, phân biệt kết quả lập danh mục đoạn với kết quả rà bản thảo.
- Bổ sung hướng dẫn cài đặt theo phiên bản, ví dụ sáng tác và quy trình chạy bộ kiểm thử Python.
