# Tìm quanh em — thí nghiệm Mixed18

Bộ đã chuẩn bị nằm trong `prepared/mixed18-v1`. Chạy các lệnh dưới đây từ thư mục gốc project. Ứng dụng tự tìm `runs/*/weights/best.pt`; tải lại trang và chọn **mixed18**.

## Dữ liệu

Manifest lưu tên file gốc, nguồn và tập. COCO phủ 18 lớp. Oxford-IIIT Pet bổ sung chó/mèo từ nhiều giống, cắt ảnh quanh vật. Dữ liệu gồm 863 / 162 / 180 ảnh train / val / test. Tách test trước khi huấn luyện, kiểm tra trùng nội dung file giữa các tập; loại một ảnh Oxford có mặt nạ không hợp lệ. Ảnh Oxford không có nhãn đầy đủ cho vật nền. Với các phần biên chưa chắc chắn của trimap, pipeline chỉ coi giá trị 1 là tiền cảnh. Khi đổi định dạng để train, giữ đường bao ngoài lớn nhất cho thú cưng; với COCO nhiều đa giác, dùng phương thức nối của Ultralytics. Test chấm bằng mặt nạ gốc COCO hoặc trimap Oxford đã cắt, lưu trong test-ground-truth.json.

Để tái tạo từ đầu: chạy `python prepare.py --train 720 --val 252 --seed 74`; tải [gói Oxford-IIIT Pet của fast.ai](https://s3.amazonaws.com/fast-ai-imageclas/oxford-iiit-pet.tgz) vào `dataset/pets-source/oxford-iiit-pet.tgz`, rồi chạy `python prepare_mixed.py`. Đối với bản dataset đã đóng gói chỉ cần giải nén vào đúng vị trí trên. Chi tiết nguồn: [COCO](https://cocodataset.org/) và [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/).

## Huấn luyện

```powershell
python train_mixed.py --device 0 --epochs 16 --batch 8 --imgsz 448
```

Dùng trình thông dịch có PyTorch CUDA để chọn GPU, hoặc `--device cpu`. Lượt thực nghiệm dùng RTX 3050 Laptop 6 GB, PyTorch 2.12.0+cu126 và Ultralytics 8.4.58. Máy này đã có CUDA trong môi trường Python tại `E:/fruit-recognition-ai-clean-v3/.venv/Scripts/python.exe`. Script ghi một thư mục chạy mới khi tên cũ đã tồn tại. Trọng số nền là `models/yolo26n-seg.pt`. Các biến đổi ảnh lúc train tác động tương ứng lên nhãn; dữ liệu val/test không tăng cường.

## Đánh giá và xuất biểu đồ

Dùng môi trường của project với pycocotools và Ultralytics 8.4.226. Ba lệnh sau dùng cùng bộ test và độ phân giải 640.

```powershell
.\.venv\Scripts\python.exe evaluate_mixed.py --weights models/yolo26n-seg.pt --out analysis/mixed18/base
.\.venv\Scripts\python.exe evaluate_mixed.py --weights runs/coco18-2/weights/best.pt --out analysis/mixed18/pilot
.\.venv\Scripts\python.exe evaluate_mixed.py --weights runs/mixed18/weights/best.pt --out analysis/mixed18/tuned
.\.venv\Scripts\python.exe report_mixed.py
```

Báo cáo HTML nhúng ảnh để mở ngoại tuyến. Thư mục figures có PNG riêng để làm slide. test-scores.csv là số liệu tổng hợp theo nguồn và loại metric; evaluation.json có AP từng lớp, PR và điểm chạm. Các cột theo epoch được lưu ở runs/mixed18/results.csv. Biểu đồ và báo cáo mặc định trình bày lượt mixed18 đã bàn giao; khi tái huấn luyện, đổi đường dẫn lượt chạy tương ứng trước khi tạo báo cáo.

Điểm chạm được mô phỏng trên nhãn thật, chưa đại diện thao tác của trẻ. Nên kiểm tra thêm cảnh gia đình và lớp học trước khi dùng mô hình làm mặc định.

