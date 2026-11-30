# FishCBIR - Hệ thống tìm kiếm ảnh cá tương đồng

## 1. Giới thiệu

Hệ thống truy hồi ảnh dựa trên nội dung
(Content-Based Image Retrieval - CBIR).

Chương trình tìm kiếm 5 ảnh cá tương đồng nhất với ảnh
truy vấn dựa trên màu sắc, hình dạng và kết cấu.

## 2. Cấu hình đặc trưng

| Loại | Đặc trưng | Số chiều |
|---|---|---:|
| Kết cấu | Spatial GLCM 4x2 | 320 |
| Kết cấu | Uniform LBP | 59 |
| Hình dạng | Geometry | 3 |
| Hình dạng | Contour Profile | 64 |
| Hình dạng | Fourier Descriptor | 16 |
| Màu sắc | HSV Histogram | 192 |
| Màu sắc | Color Moments | 9 |
| Màu sắc | Spatial HSV | 288 |
| Tổng cộng | 8 nhóm đặc trưng | 951 |

- Cơ sở dữ liệu: SQLite.
- Dataset: 1000 ảnh cá.
- Thuật toán: Brute-force k-NN.
- Số kết quả trả về: Top 5.
- Trọng số: 12.5% cho mỗi nhóm đặc trưng.

## 3. Yêu cầu môi trường

- Windows 10/11.
- Python 3.12.
- Git và Git LFS.
- Không yêu cầu GPU.

## 4. Tải mã nguồn

```powershell
git lfs install
git clone https://github.com/jasonnismee/fishCIBR_final.git
cd fishCIBR_final
git lfs pull
```

## 5. Cài đặt lần đầu

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Kiểm tra hệ thống:

```powershell
.\.venv\Scripts\python.exe main.py --check
```

## 6. Khởi chạy ứng dụng

Nhấp đúp vào file RUN_FISHCBIR.bat.

Hoặc chạy lệnh:

```powershell
.\.venv\Scripts\python.exe main.py
```

Không cần mở VS Code.
Không cần giải nén images.zip.
Không cần trích xuất lại vector đặc trưng.

## 7. Hướng dẫn sử dụng

1. Nhập ID ảnh hoặc chọn ảnh cá từ máy tính.
2. Bấm nút tìm kiếm.
3. Quan sát 5 ảnh tương đồng nhất.
4. Bấm vào ảnh kết quả để xem chi tiết.

Ảnh truy vấn nên chứa một con cá, nền trắng hoặc
sáng màu, góc nhìn ngang và đầu hướng sang trái.

## 8. Quy trình xử lý

Ảnh truy vấn
-> Tiền xử lý và tách nền
-> Trích xuất 951 chiều đặc trưng
-> Tính khoảng cách đã chuẩn hóa
-> Tổng hợp khoảng cách theo trọng số
-> Sắp xếp tăng dần
-> Trả về Top 5.

## 9. Lựa chọn cấu hình

Cấu hình Spatial GLCM 4x2 được lựa chọn dựa trên
kết quả khảo sát Index NDCG@5.

| Tổng số chiều | Index NDCG@5 |
|---:|---:|
| 671 | 0.774160 |
| 711 | 0.783790 |
| 751 | 0.784567 |
| 871 | 0.793328 |
| 951 | 0.794413 |

Kết quả trên được đánh giá bằng 36 truy vấn nội bộ
bổ sung. Đây là chỉ số tham chiếu kỹ thuật, không
phải độ chính xác phân loại loài cá hay thước đo
tuyệt đối về sự tương đồng thị giác.

## 10. Cấu trúc project

- main.py: Khởi chạy chương trình.
- fishcbir/: Các module xử lý ảnh và truy hồi.
- data/: Cơ sở dữ liệu đặc trưng.
- images.zip: Bộ dữ liệu ảnh.
- evaluation/: Kết quả thực nghiệm.
- model.json: Cấu hình hệ thống.
- requirements.txt: Danh sách thư viện.
- RUN_FISHCBIR.bat: Khởi chạy giao diện trên Windows.
- README.md: Tài liệu hướng dẫn.

