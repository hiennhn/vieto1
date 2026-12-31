<p align="center"><img src="assets/vieto1.png" alt="Vieto1" width="580"></p>

**Skill sáng tác và biên tập truyện tiếng Việt cho Codex và ChatGPT**

Vieto1 giúp bạn phát triển dàn ý thành cảnh truyện, viết tiếp theo điểm nhìn đã chọn và biên tập lời thoại theo giọng từng nhân vật. Khi rà bản thảo, Vieto1 đối chiếu diễn biến với dữ kiện bạn cung cấp và dùng Python để kiểm tra hình thức văn bản.

[Phiên bản 1.20.0](CHANGELOG.md) · [Hướng dẫn kiểm định](references/release-workflow.md) · [Quy tắc sáng tác](SKILL.md)

## Điểm mới trong 1.20.0

- Bổ sung [thi pháp đối chiếu và nhân quả](references/contrast-and-craft.md), từ bức ép, đối lập, đối lặp và ngoại lệ đến ngôn ngữ, điểm nhìn, nhịp và chủ đề. Đây là lựa chọn theo cảnh, không phải công thức bắt buộc.
- Giữ cổng kỹ thuật schema 5 và các điều kiện trước đó. Bản công khai giữ nguyên các script và bộ kiểm thử kỹ thuật của 1.19.1; hướng dẫn mới không bắt buộc mọi cảnh phải có xung đột, đối lập hoặc ngoại lệ.

## Điểm mới trong 1.19.1

- **Không lược thoại trong cảnh:** mọi lời nói nghe được đang diễn ra đều phải được viết trực tiếp, kể cả lời phụ và cuối cảnh. Bộ dò chỉ tạo ứng viên rà ngữ cảnh; giữ ứng viên lời gián tiếp phải khai phân loại hợp lệ.

## Nền tảng 1.19.0

- **NR/ND:** dựng trọn quá trình trọng tâm, phân biệt lược kể sai với nén có chủ ý.
- **AT:** đối chiếu hợp đồng ý định đã lập trước khi viết với bằng chứng trên bản cuối.
- **Character Voice & Agency:** phân biệt mục đích, nhận thức, cách nói, hành động và giới hạn của mỗi nhân vật.
- **Redundancy:** so sánh chức năng tương tác, dấu vân tay cấu trúc cảnh và mô típ lịch sử thực có.

Một cổng `check_release.py` duy nhất, schema 5; duy trì tỷ lệ dưới 8% đoạn thuần kể một câu trong từng khối, tách thoại và mức sàn 3.000 đơn vị cách trắng cho chương hoàn chỉnh. Tham khảo [hướng dẫn chất lượng tự sự](references/literary-quality.md). Khi kiểm trên bản đã sửa, lập lại inventory và review tương ứng.

## Cài đặt trong Codex

Trong thư mục gốc của dự án, chạy hai lệnh sau với Git và Bash.

```bash
mkdir -p .agents/skills
git clone --branch main --depth 1 https://github.com/hiennhn/vieto1.git .agents/skills/vieto1
```

Nếu đã có thư mục `.agents/skills/vieto1`, hãy kiểm tra phiên bản hiện tại trước khi cài. Mở phiên Codex mới trong dự án và gọi `$vieto1`. Nếu đã cài từ repository này và thư mục không có thay đổi riêng, cập nhật bằng `git -C .agents/skills/vieto1 pull --ff-only` rồi mở phiên mới.

## Ví dụ sử dụng

**Phát triển cảnh từ dàn ý**

> $vieto1 Viết cảnh hai chị em dọn quán sau cơn mưa. Người chị đã nhận việc ở xa nhưng chưa kể cho em. Giữ điểm nhìn của người em và kết cảnh khi cả hai kéo cửa sắt xuống.

**Biên tập bản thảo**

> $vieto1 Rà đoạn dưới đây. Giữ nguyên thứ tự sự kiện và cách xưng hô. Bỏ lượt giao tiếp trùng chức năng không cần thiết; giữ đầy đủ lời nói thực sự diễn ra.

Dán bản thảo sau yêu cầu. Nếu viết tiếp một chương, hãy cung cấp đoạn kết trước đó và những chi tiết cần giữ nhất quán. Với chương hoàn chỉnh, Vieto1 kiểm tra độ dài tối thiểu 3.000 đơn vị cách trắng và tỷ lệ đoạn thuần kể một câu dưới 8% trong từng khối.

## Kiểm thử và rà bản thảo

Bộ kiểm tra dùng thư viện chuẩn Python và đã được thử trên Python 3.12. Chạy các lệnh dưới đây từ thư mục chứa `SKILL.md`.

```sh
python3 -B -m unittest discover -s tests
```

**Từ 1.19.0**, quy trình sử dụng schema 5: lập hợp đồng ý định `plan.json` trước khi viết, đối chiếu yêu cầu và trích dẫn thực trên bản cuối. Sổ schema cũ không còn hợp lệ, kể cả khi bản thảo chưa thay đổi. Từ 1.19.1, ứng viên lời gián tiếp được giữ phải có speech_disposition hợp lệ.

Để kiểm một chương, thay `draft.md` bằng đường dẫn tới bản thảo UTF-8. Lập `plan.json` trước khi viết; sau đó tạo sổ rà `review.json` theo [quy trình kiểm định](references/release-workflow.md) giữa hai lệnh. Với cảnh hoặc đoạn lẻ, bỏ `--min-words 3000` và đặt đúng phạm vi trong plan.

```sh
python3 scripts/check_release.py draft.md --plan plan.json --min-words 3000 --inventory > inventory.json
python3 scripts/check_release.py draft.md --plan plan.json --min-words 3000 --review review.json
```

Đọc lại toàn văn để đánh giá mức triển khai, chuyển hóa chỉ thị, giọng/tự chủ nhân vật, sự lặp theo chức năng và tính nhất quán. Kết quả tự động chỉ xác nhận các điều kiện kỹ thuật, cấu trúc và vị trí bằng chứng; không chứng nhận chất lượng văn học. Giữ bản thảo, hợp đồng và sổ rà riêng ngoài kho.
