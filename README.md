<p align="center"><img src="assets/vieto1.png" alt="Vieto1" width="580"></p>

**Skill sáng tác và biên tập truyện tiếng Việt cho Codex và ChatGPT**

Vieto1 giúp bạn phát triển dàn ý thành cảnh truyện, viết tiếp theo điểm nhìn đã chọn và biên tập lời thoại theo giọng từng nhân vật. Khi rà bản thảo, Vieto1 đối chiếu diễn biến với dữ kiện bạn cung cấp và dùng Python để kiểm tra hình thức văn bản.

[Phiên bản 1.17.1](CHANGELOG.md) · [Hướng dẫn kiểm định](references/release-workflow.md) · [Quy tắc sáng tác](SKILL.md)

## Cài đặt trong Codex

Trong thư mục gốc của dự án, chạy hai lệnh sau với Git và Bash.

```bash
mkdir -p .agents/skills
git clone --branch main --depth 1 https://github.com/hiennhn/vieto1.git .agents/skills/vieto1
```

Nếu đã có thư mục `.agents/skills/vieto1`, hãy kiểm tra phiên bản hiện tại trước khi cài. Mở phiên Codex mới trong dự án và gọi `$vieto1`.

## Ví dụ sử dụng

**Phát triển cảnh từ dàn ý**

> $vieto1 Viết cảnh hai chị em dọn quán sau cơn mưa. Người chị đã nhận việc ở xa nhưng chưa kể cho em. Giữ điểm nhìn của người em và kết cảnh khi cả hai kéo cửa sắt xuống.

**Biên tập bản thảo**

> $vieto1 Rà đoạn dưới đây. Giữ nguyên thứ tự sự kiện và cách xưng hô. Rút gọn những câu thoại nhắc lại điều cả hai nhân vật đã biết.

Dán bản thảo sau yêu cầu. Nếu viết tiếp một chương, hãy cung cấp đoạn kết trước đó và những chi tiết cần giữ nhất quán. Với chương hoàn chỉnh, Vieto1 kiểm tra độ dài tối thiểu 2.000 từ và tỷ lệ đoạn thuần kể một câu dưới 8% trong từng khối.

## Kiểm thử và rà bản thảo

Bộ kiểm tra dùng thư viện chuẩn Python và đã được thử trên Python 3.12. Chạy các lệnh dưới đây từ thư mục chứa `SKILL.md`.

```sh
python3 -B -m unittest discover -s tests
```

**Từ 1.17.1**, hãy tạo lại inventory và sổ rà theo schema 3. Sổ schema 2 không còn hợp lệ, kể cả khi bản thảo chưa thay đổi.

Để kiểm một chương, thay draft.md bằng đường dẫn tới bản thảo UTF-8. Tạo sổ rà review.json theo [quy trình kiểm định](references/release-workflow.md) giữa hai lệnh.

```sh
python3 scripts/check_release.py draft.md --min-words 2000 --inventory > inventory.json
python3 scripts/check_release.py draft.md --min-words 2000 --review review.json
```

Đọc lại toàn văn để đánh giá động cơ, giọng và tính nhất quán. Kết quả tự động chỉ xác nhận các điều kiện kỹ thuật. Giữ bản thảo và sổ rà riêng ngoài kho.
