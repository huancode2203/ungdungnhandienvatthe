# Ứng dụng thị giác máy tính hỗ trợ trẻ em rèn luyện khả năng nhận biết và xác định vật thể

**Đề tài dự thi HUIT SSIIC 2026.** Sinh viên thực hiện: Phạm Đăng Huấn và Bùi Quang Long, lớp 14DHTH14. Giảng viên hướng dẫn: Đinh Thị Mận.

**Tìm quanh em** tạo trò chơi tiếng Việt từ ảnh thật. Khi ứng dụng hỏi “Tìm quả chuối nhé!”, trẻ nghe tên rồi chạm vào quả chuối trên màn hình. Mô hình phân đoạn xác định vùng của từng vật để ứng dụng chọn câu hỏi, kiểm tra điểm chạm và cắt vật vừa tìm thành hình dán.

![Ảnh chụp lượt chơi tìm quả chuối với vùng gợi ý màu xanh](docs/luot-choi.jpg)

## Chơi thử trên Windows

Cài Python 3.11 và Git. Mở PowerShell, chạy lần lượt:

```powershell
git clone https://github.com/huancode2203/ungdungnhandienvatthe.git
cd ungdungnhandienvatthe
.\Cai-dat.cmd
.\Mo-ung-dung.cmd
```

Mở [ứng dụng trên máy](http://127.0.0.1:8765) và giữ cửa sổ máy chủ mở khi chơi. Trọng số, âm thanh và 50 ảnh thuộc 6 chủ đề đi kèm mã nguồn. Trong mục **Người lớn**, chọn **full18-3** để trải nghiệm mô hình nhóm đã tinh chỉnh.

- **Tìm ba sao:** nghe tên tiếng Việt rồi chạm vào vật được hỏi.
- **Săn sao 60 giây:** tìm vật theo yêu cầu trong thời gian giới hạn.
- **Chạm để khám phá:** tự chọn vật trong ảnh để nghe tên. Mở **Sổ của bé** để xem lại hình dán.

Ngay trên sân chơi, mục **Ảnh của bé** có ba nút: **Chọn ảnh từ máy** để chọn một hoặc nhiều ảnh JPG, PNG, WebP; **Chụp ảnh** để mở camera; và **Xem ảnh đã thêm** để mở thư viện cá nhân. Chạm ảnh để chơi, dùng nút đổi tranh để chuyển qua các ảnh cá nhân. Thư viện lưu trên trình duyệt hiện tại và cho phép xóa từng ảnh.

Ứng dụng hỗ trợ 18 loại vật dụng, trái cây và động vật. Người dùng có thể chọn tranh trong thư viện, tải ảnh hoặc chụp một khung hình bằng camera. Ảnh được xử lý trên máy chạy ứng dụng.

## Kết quả đánh giá

Hai mô hình được so sánh trên cùng 180 ảnh kiểm tra.

| Phép đo | YOLO26n-seg gốc | full18-3 |
|---|---:|---:|
| Mask AP | 0,3086 | 0,3165 |
| Điểm chạm mô phỏng được chấm đúng | 323/513 | 334/513 |
| Ảnh tạo được mục tiêu để hỏi | 159/180 | 163/180 |
| Tên gợi ý khớp nhãn thật | 217/237 | 223/252 |

Mô hình tinh chỉnh chấm đúng thêm 11 điểm chạm. Tỷ lệ tên gợi ý khớp nhãn giảm từ 91,6% xuống 88,5%. Các phép đo mô tả hoạt động của phần mềm. Hiệu quả học tập cần được đánh giá qua thử nghiệm với trẻ.

Xem [kết quả mô hình gốc](evaluation/coco-base.json), [kết quả mô hình của nhóm](evaluation/full18-3.json) và [hướng dẫn huấn luyện, đánh giá](docs/huan-luyen.md).
