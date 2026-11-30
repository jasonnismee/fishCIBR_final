# FishCBIR FINAL — 951 chiều

Bản độc lập, một cấu hình duy nhất. Dựa trên mã nguồn trích xuất và dataset của commit `292ee9bf8a62bb0e868d76a0aaffe3ed2a98e0c4`. Không cần clone repo hoặc ghép với phiên bản cũ. Không cần giải nén images.zip bên trong.

## Windows PowerShell

Giải nén toàn bộ ZIP ra D:\FishCBIR_FINAL. Thư mục đó phải chứa main.py, requirements.txt, images.zip và data\fish.db.

```powershell
cd D:\FishCBIR_FINAL
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe main.py
```

Sau lần cài đầu tiên có thể mở RUN_FISHCBIR.bat. Không cần kích hoạt venv nếu gọi python bằng đường dẫn trên. Chạy từ đúng thư mục chứa main.py.

## Sử dụng

Nhập ID 0000–0999 hoặc chọn ảnh ngoài, bấm TÌM TOP 5. Nếu đã chọn ảnh ngoài, nút Dùng ID bỏ lựa chọn ảnh ngoài. Bấm ảnh nhỏ để phóng to. Tự lưu CSV/JSON/PNG trong outputs. D càng nhỏ càng giống; D không phải phần trăm. CSV lưu cả đóng góp màu sắc, hình dạng, kết cấu; tổng ba đóng góp bằng D. Ảnh ngoài dùng ngưỡng nền 245, ảnh trong CSDL dùng mask và vector đã tính với ngưỡng 250. Kiểm tra mask: nền phức tạp, cá quay hướng khác hay ảnh crop sát có thể gây lỗi. Không tự đảo hướng. Có thể thử ngưỡng khác bằng CLI.

```powershell
.\.venv\Scripts\python.exe main.py --query-image test_fish.jpg
.\.venv\Scripts\python.exe main.py --query-id 0334
```

## Cấu hình cuối

GLCM 4 cột x 2 hàng trên bounding box đối tượng, 8 vùng × 2 khoảng cách × 4 hướng × 5 thống kê = 320 chiều; LBP 59; Geometry 3; Contour 64; Fourier 16; HSV 192; RGB Moments 9; Spatial HSV 288. Tổng 951 chiều. Mỗi nhóm đặc trưng có trọng số 1/8 sau hiệu chuẩn median. Màu 37,5%, dáng 37,5%, kết cấu 25%. Brute-force k-NN, top 5, loại chính ảnh truy vấn và ảnh trùng byte. GLCM chỉ tính cặp cùng vùng thuộc mask; nếu dưới 16 cặp, dùng thống kê toàn cá tại cùng offset. CSDL mới có 1.000 ảnh, 8.000 vector, chỉ một cấu hình GLCM 320 chiều. Mã nguồn của descriptor gốc được giữ để tái sử dụng; global GLCM là bước nội bộ, không phải chế độ truy hồi. SQLite đọc chỉ-đọc, kiểm tra SHA256 dataset và DB trước khi truy hồi.

## Lựa chọn theo chỉ số

Bảng evaluation/summary.csv lưu kết quả thực nghiệm trước đó. Chọn dòng combined, 4x2 theo Index NDCG@5 cao nhất trong 5 cấu hình chia vùng được thử, giữ nguyên 7 nhóm khác và trọng số. Trên 14 truy vấn: 0.754444 (global: 0.722100); trên 36 truy vấn bổ sung: 0.794413 (global: 0.774160). Đây là chỉ số tham chiếu RGB, mask IoU và Sobel edge cosine, không phải ground truth thị giác. 14 và 36 truy vấn đều nằm trong gallery; lựa chọn mang tính khảo sát, chưa kiểm định độc lập. Human NDCG cao nhất thuộc 2x1 (0.725032), 4x2 đạt 0.723854. Không tuyên bố tối ưu tuyệt đối hoặc tối ưu mọi tổ hợp/trọng số. Giữ nguyên cấu hình 4x2 đã được đo, không ghép thêm trọng số học từ cấu hình 671.

## Kiểm thử

- SQLite integrity_check: ok. 1.000 ảnh và 8.000 vector.
- Top 5 của 50 truy vấn nội bộ khớp bảng per_query.csv của thí nghiệm 4x2 combined.
- 0334: 0347, 0590, 0892, 0555, 0356.
- test_fish.jpg: 0912, 0563, 0535, 0587, 0613.
- Kiểm thử nút TÌM TOP 5 trong Tkinter trên Linux (màn hình ảo); chưa kiểm thử trên Windows máy người dùng.

Không ghi đè repo cũ. Thư mục evaluation chỉ là minh chứng chọn mô hình, không có lựa chọn chế độ trong GUI.
