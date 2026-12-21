# Buổi 2 · Theo dõi và phát hành model bằng MLflow

Ngày 18/01/2027 · 150 phút · Người triển khai bổ sung code sau. Mục tiêu là từ cùng snapshot buổi 1, truy lại được mỗi thí nghiệm và chuyển một phiên bản đã kiểm tra sang buổi 3. Dùng [lab cuối DVC](../01-dvc/05-s3) làm nguồn và [API cuối](../03-monitoring/05-drift) làm bên nhận.

## Hợp đồng đầu vào

Nhận URL hoặc thư mục Git của **lab đã chạy**, SHA commit sạch, tên và URL kho DVC cùng quyền đọc riêng. Repo giáo trình chỉ có mã mẫu. Khi chưa có remote, dùng run.ps1 trong bản sao mới, commit metadata theo buổi 1. Khi đã có remote, clone lab, checkout SHA và thực hiện trong môi trường DVC.

~~~powershell
dvc remote add --local -d upstream $url
dvc pull
dvc status
dvc repro
dvc metrics show
~~~

Dừng nếu dữ liệu thay đổi ngoài dự kiến. Kiểm tra các tệp sau trước khi tạo run.

| Tệp | Ý nghĩa |
|---|---|
| raw.dvc, dvc.lock | Hash snapshot và trạng thái stage fit |
| raw/category.txt, raw/{train,validation,test_public} | Một sản phẩm mỗi lần chạy. Chỉ train/good để fit, validation/good để đặt ngưỡng, test_public để đánh giá cuối |
| manifest.json | Đường dẫn tương đối → SHA-256 nội dung. SHA-256 byte của chính manifest là data_id |
| params.yaml | shots nguyên dương, quantile trong (0,1) |
| detector.py, train.py | Hàm suy luận dùng chung và lệnh huấn luyện CPU |
| metrics.json | good_flag_rate là FPR, bad_flag_rate là recall ở mức ảnh, đều trong [0,1] |
| bundle/ | Phiên bản local để đối chiếu với bản export |

## Năm phần cần triển khai

1. **20 phút · Một run đầu tiên.** Ghim phiên bản MLflow trong môi trường riêng. Viết README khởi động tracking server localhost:5000 với SQLite và thư mục artifacts bền vững, đặt tracking URI từ biến môi trường. Tạo experiment theo category. Log snapshot baseline và chỉ cách tìm lại bằng UI sau restart.
2. **35 phút · Từ run sang so sánh.** Viết CLI nhận đường dẫn lab, shots và quantile. Mỗi cấu hình chạy trong bản sao riêng, giữ nguyên raw. Gọi dvc repro, đọc kết quả sau khi lệnh thành công. Log params, threshold, số mẫu, thời gian, git_sha gốc, hash raw.dvc, data_id, category và phiên bản môi trường. Lưu params.yaml thực tế, lock, manifest và mã detector kèm run. Đánh dấu FAILED khi lỗi, không đăng ký bản thiếu artifact.
3. **30 phút · Chọn ứng viên.** Thử shots 1, 4, 8 nếu đủ ảnh. Cố định quantile 0.95. So sánh độ ổn định điểm trên validation tốt và thời gian fit, ghi tiêu chí trước khi xem test. Không chọn theo test_public. Với baseline đã có số test trong metrics.json, tách bước đánh giá khỏi train khi xây vòng lặp, chỉ log hai tỷ lệ test cho bản đã chọn. Ghi lý do chọn vào tag final=true.
4. **35 phút · Registry.** Đóng gói detector với MLflow pyfunc, mô tả input là ảnh PNG mã hóa base64 trong cột image, output score, brightness, flagged. Kiểm tra trên cùng ảnh với detector.py. Đăng ký tên theo category, gán alias candidate, chỉ chuyển champion sau smoke test. Ghi version cũ để thử rollback. Phân biệt run ID với model version.
5. **30 phút · Bàn giao.** Viết lệnh export nhận tên và alias, resolve version cụ thể, tải artifact đúng run về thư mục mới, kiểm tra schema, hash và số dòng. Xuất hai tệp dưới đây, lưu biên bản ngoài bundle gồm URI, version, SHA và checksum từng tệp. Hướng dẫn chạy lại từ máy sạch và khôi phục champion cũ.

## Đầu ra bắt buộc cho monitoring

- `bundle/model.json` UTF-8 với schema số 1, category chuỗi, data_id chuỗi SHA-256, run_id chuỗi MLflow thực, shots, quantile, threshold hữu hạn [0,1], center gồm 256 số hữu hạn [0,1]. Sao chép bản DVC rồi đổi run_id trên bản export. Không sửa cache.
- `bundle/reference.csv` có header chính xác `brightness,score`, ít nhất 50 dòng số hữu hạn từ validation/good của đúng model. Không trộn category, test hay model khác.
- Quy ước ảnh grayscale PIL bilinear 16×16, flatten theo hàng, chia 255. brightness là trung bình vector, score là trung bình trị tuyệt đối chênh lệch với center. flagged khi score > threshold. Nếu thay bằng DINOv2 cần thống nhất schema mới và cập nhật hai đầu.

## Điều kiện nghiệm thu

Chép bundle vào bản sạch 05-drift, chạy theo README và đối chiếu GET /health với run đã promote. POST /predict bằng byte ảnh thật, so score với pyfunc sai số tối đa 1e-6 và cùng flagged. Gửi 50 ảnh, xem /report và truy vấn Loki theo run_id. Tắt tracking server và thử lại API. Thử bundle thiếu reference hoặc sai schema phải bị từ chối. Bàn giao lệnh chạy, một run ID, version, biên bản và cách rollback. Không đưa ảnh, token hay database vào Git.
