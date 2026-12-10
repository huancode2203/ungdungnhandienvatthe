# Huấn luyện và đánh giá

Ứng dụng sử dụng Flask, PyTorch và YOLO26n-seg. Nhóm kết hợp 18 lớp từ COCO với ảnh chó, mèo của Oxford-IIIT Pet. Lần huấn luyện full18-3 dùng 48.219 ảnh huấn luyện, 636 ảnh xác thực và 180 ảnh kiểm tra. [Nhật ký chỉ số theo epoch](../evaluation/full18-3-training.csv).

## Chuẩn bị dữ liệu

Từ [COCO 2017](https://cocodataset.org/#download), giải nén ảnh vào `dataset/train2017` và `dataset/val2017`. Đặt `instances_train2017.json` và `instances_val2017.json` trong `dataset/annotations`. Tải [gói Oxford-IIIT Pet](https://s3.amazonaws.com/fast-ai-imageclas/oxford-iiit-pet.tgz) vào `dataset/pets-source/oxford-iiit-pet.tgz`.

Sau khi chạy bước cài đặt trong README, dùng PowerShell tại thư mục gốc:

```powershell
.\.venv\Scripts\python.exe prepare.py --train 720 --val 252 --seed 74
.\.venv\Scripts\python.exe prepare_mixed.py
```

## Huấn luyện

Chuẩn bị môi trường PyTorch hỗ trợ CUDA cho bước huấn luyện đầy đủ. Nếu dùng môi trường GPU riêng, đặt biến `TIMQUANHEM_CUDA_PYTHON` tới tệp python.exe của môi trường đó. Bắt đầu từ kho mã mới và chạy hai bước theo thứ tự:

```powershell
.\.venv\Scripts\python.exe train_mixed.py
.\Train-Full.cmd --all-targets --val-images 600
```

Bước đầu tạo trọng số khởi tạo trong `runs/mixed18/weights/best.pt`. Bước tiếp theo tinh chỉnh trên toàn bộ ảnh COCO có lớp mục tiêu và phần dữ liệu Oxford. Chương trình tạo thư mục riêng cho lần chạy và đánh giá trọng số tốt nhất trên tập kiểm tra cố định.

## Đánh giá lại mô hình đi kèm ứng dụng

Sau khi chuẩn bị dữ liệu, có thể chạy trực tiếp:

```powershell
.\.venv\Scripts\python.exe evaluate_mixed.py --weights models/yolo26n-seg.pt --out evaluation/local-base
.\.venv\Scripts\python.exe evaluate_mixed.py --weights runs/full18-3/weights/best.pt --out evaluation/local-full18
```
