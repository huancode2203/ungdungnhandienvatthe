# Ứng dụng thị giác máy tính hỗ trợ trẻ em rèn luyện khả năng nhận biết và xác định vật thể

Trò chơi **Tìm quanh em** dùng tiếng Việt để hướng dẫn trẻ tìm vật trong ảnh. Bản mẫu có 18 loại vật thể, 50 ảnh theo 6 chủ đề và 3 chế độ chơi. Người chơi cũng có thể tải ảnh hoặc chụp một khung hình bằng camera.

## Chạy trên Windows

Cài Python 3.11, mở Command Prompt rồi chạy:

```bat
git clone https://github.com/huancode2203/ungdungnhandienvatthe.git
cd ungdungnhandienvatthe
Cai-dat.cmd
Mo-ung-dung.cmd
```

Mở http://127.0.0.1:8765. Ứng dụng chạy cục bộ với Flask và YOLO26n-seg. Trong mục **Người lớn**, chọn mô hình COCO gốc hoặc phiên bản đã tinh chỉnh như **full18-3**. Trọng số và ảnh mẫu đi kèm repo nên có thể chơi ngay sau khi cài thư viện.

## Huấn luyện và đánh giá

Để tái tạo dữ liệu huấn luyện, chuẩn bị ảnh và nhãn COCO 2017 cùng Oxford-IIIT Pet theo [hướng dẫn Mixed18](HUONG-DAN-MIXED18.md). Xem [hướng dẫn huấn luyện đầy đủ](TRAIN-FULL.md) để chạy Train-Full.cmd và đánh giá. Trên máy dùng môi trường CUDA riêng, đặt biến TIMQUANHEM_CUDA_PYTHON tới python.exe của môi trường đó.

Mã nguồn ứng dụng nằm trong app.py, templates và static. Các tệp prepare, train, evaluate và report ở thư mục gốc phục vụ xử lý dữ liệu, huấn luyện và lập báo cáo. Kết quả thực nghiệm nằm trong runs và analysis. Dữ liệu huấn luyện thô được tải riêng.
