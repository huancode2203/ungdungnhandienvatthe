# Train-Full trên máy Lenovo

Sau khi ảnh ở dataset/train2017 (hoặc dataset/train2017/train2017), chạy trong PowerShell:

```powershell
cd E:\NhanDienDoVat
.\Train-Full.cmd
```

Lệnh dùng môi trường CPU của project cho chuyển nhãn và chấm test, gọi Python có CUDA sẵn trên máy để huấn luyện. Không cần activate môi trường. Có thể trỏ tới Python CUDA khác qua biến TIMQUANHEM_CUDA_PYTHON. Mặc định chọn 10.000 ảnh COCO train, 600 ảnh COCO validation và giữ các ảnh Oxford của Mixed18 theo tập ban đầu. Bộ test 180 ảnh giữ nguyên. Pipeline lọc theo 18 lớp, loại crowd, chuẩn hóa đa giác, tránh trùng tệp bằng SHA-256, tạo manifest, data.yaml và nhãn YOLO. Nếu bộ đã được chuẩn bị đầy đủ cho đúng cấu hình, lần chạy sau dùng lại. Các ảnh chỉ có những vật ngoài 18 lớp không thuộc bộ lấy mẫu này.

Train tiếp từ runs/mixed18/weights/best.pt, cập nhật toàn mạng, ảnh 512, batch 8, AMP, AdamW, cosine LR và warm-up 2 epoch. Dữ liệu train có lật ngang, xoay nhẹ, biến đổi HSV/tỉ lệ, mosaic có xác suất 0,25 và tắt 8 epoch cuối. Tối đa 50 epoch; dừng sớm sau 10 epoch không cải thiện theo tiêu chí validation của Ultralytics. Không cache toàn bộ ảnh vào RAM. Số worker được chọn theo RAM khả dụng (0–4); trên Windows nhiều worker có thể làm thiếu bộ nhớ. Có thể dùng --workers 0 nếu gặp lỗi cấp phát bộ nhớ; nếu CUDA hết VRAM dùng --batch 4 cho lượt mới. Khi cần xem tham số chạy: .\Train-Full.cmd --help.

Mỗi lượt mới có thư mục riêng trong runs/full18, full18-2, ... Tải lại ứng dụng để chọn mô hình khi quá trình train hoàn tất. weights/best.pt dùng để suy luận, weights/last.pt dùng để tiếp tục một lượt bị gián đoạn sau khi đã lưu checkpoint. Trong PowerShell:

```powershell
.\Train-Full.cmd --resume ".\runs\full18\weights\last.pt"
```

Dùng đúng thư mục của lượt đang chạy. Khi huấn luyện kết thúc bình thường, checkpoint có thể được lược bỏ trạng thái optimizer và không dùng để resume nữa. last.pt chưa có nếu ngắt trước lần lưu đầu tiên.

Để xem kết quả: results.csv và results.png chứa loss/metrics theo epoch; confusion matrix và đường PR do Ultralytics xuất cùng lượt. test/evaluation.json lưu điểm so sánh trên tập test cố định, chạy sau khi chọn best.pt. Nếu chỉ cần chấm lại: .\.venv\Scripts\python.exe evaluate_mixed.py --weights runs/full18/weights/best.pt --out runs/full18/test.

Khi train loss giảm nhưng val loss tăng và mask mAP chững qua nhiều epoch, ưu tiên best.pt, rà lại nguồn ảnh và nhãn. Nếu train/val cùng thấp và đường học còn tiến bộ ở cuối, kiểm tra nhãn và cân nhắc huấn luyện lâu hơn ở lần tiếp theo. Chọn thay đổi bằng validation. Tập test Mixed18 đã dùng để so sánh các phiên bản trước; để đánh giá cuối cùng ngoài thực tế nên dành riêng ảnh gia đình/lớp học mới.
