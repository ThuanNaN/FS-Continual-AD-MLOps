# Kiểm tra drift với Evidently · 45 phút

Từ gốc repo trong môi trường monitoring đã chuẩn bị theo [README](../../README.md), chạy phần này độc lập. Chọn đúng một cách tạo bundle trong thư mục mới. Nếu đã có bundle thì bỏ qua demo.py.

~~~powershell
Push-Location ./03-monitoring/05-drift
python demo.py
# Hoặc thay dòng trên bằng
# Copy-Item -Recurse "$lab/bundle" ./bundle
# Hoặc chép bundle do MLflow export vào đây
docker compose up -d --build
docker compose ps
~~~

Đợi API sẵn sàng. Mở PowerShell thứ hai ở cùng thư mục, kích hoạt lại môi trường nếu cần.

~~~powershell
Invoke-RestMethod http://127.0.0.1:8000/health
python send.py --count 1
python send.py --count 1 --factor 1.8
~~~

So sánh score và flagged. Với bundle demo, ảnh sáng hơn phải vượt ngưỡng. Kiểm tra run_id để biết bản nào đang phục vụ. Khi dùng model thật, thêm `--source "$lab/raw/test_public/good"` vào các lệnh gửi ảnh, rồi thử thư mục bad. Script lặp vòng nếu thiếu ảnh, nên dùng đủ ảnh riêng biệt khi phân tích thực tế.

Mở [Targets](http://localhost:9090/targets) chờ detector UP. Prometheus đọc /metrics/ mỗi 5 giây. Chờ ít nhất một lượt scrape trước khi tạo tải.

~~~powershell
python send.py
python send.py --factor 1.8
curl.exe -i -X POST --data-binary invalid http://127.0.0.1:8000/predict
curl.exe http://127.0.0.1:8000/metrics/
~~~

Ảnh hỏng trả 400 và tăng outcome error. Đợi 10 giây, mở [Prometheus](http://localhost:9090) và chạy lần lượt `ad_requests_total`, `sum by(outcome) (rate(ad_requests_total[1m]))` và `histogram_quantile(0.95, sum by(le) (rate(ad_seconds_bucket[1m])))`. Counter tích lũy từ khi khởi động. Rate đo số yêu cầu mỗi giây, p95 ước lượng từ histogram theo giây. Nếu rate trống, chờ thêm hai lần scrape rồi gửi lại.

Mở [Grafana](http://localhost:3000/d/mvtec) bằng admin/admin lần đầu, đổi mật khẩu khi được hỏi. Tìm MVTec Lab nếu đường dẫn chuyển về trang chủ. Dashboard và nguồn dữ liệu được nạp từ file.

~~~powershell
python send.py --count 120
Start-Sleep 10
python send.py --count 120 --factor 1.8
~~~

Đặt khoảng xem 15 phút, so sánh Mean score và Flagged fraction với p95. Tỷ lệ flagged chỉ tính request thành công. Khoảng không có request có thể trống do mẫu số bằng 0. Nếu dashboard trống, kiểm tra Targets, sau đó vào Explore chọn Prometheus và chạy `up`.

Đợi [Loki ready](http://localhost:3100/ready), chạy `python send.py --factor 1.8` và sao chép request_id cuối. Vào Grafana → Explore → Loki, chọn 15 phút gần nhất.

~~~logql
{job="detector"} | json | flagged="true"
{job="detector"} | json | request_id="THAY_ID"
~~~

Đối chiếu score và run_id với phản hồi. Chỉ job là nhãn lưu trữ, ID nằm trong JSON để tránh quá nhiều chuỗi thời gian. Dừng Loki bằng `docker compose stop loki`, gửi một ảnh rồi xem ad_log_errors_total trong Prometheus. API vẫn trả kết quả, log còn ở `docker compose logs api`. Chạy `docker compose start loki` rồi chờ ready. Demo gửi log trực tiếp, không tự phát lại log đã mất.

Khởi động lại API để xóa cửa sổ trong RAM, đợi /health rồi chạy hai đợt riêng biệt.

~~~powershell
docker compose restart api
# Đợi /health trả về 200
python send.py --count 20
curl.exe -i http://localhost:8000/report
python send.py --count 40
curl.exe -f http://localhost:8000/report -o normal.html
python send.py --factor 1.8
curl.exe -f http://localhost:8000/report -o drift.html
~~~

Mở hai file HTML và so sánh phân phối brightness, score. Trước 50 ảnh /report trả 409 và ad_drift bằng -1. Sau đó kiểm định KS hai mẫu trên 50 ảnh gần nhất với từng cột reference, p < 0.01 cho cờ 1, còn lại 0. Evidently dùng DataDriftPreset với tiêu chí riêng nên kết luận có thể khác. Trên Grafana xem KS drift rồi tìm request tương ứng trong Loki.

Gửi lại 60 ảnh bình thường và xem cờ phục hồi. Drift phản ánh thay đổi phân phối. Muốn kết luận chất lượng giảm phải đối chiếu nhãn thật. Lab dùng một worker, một category, cửa sổ mất khi restart.

**Kết thúc** chạy `docker compose down` trước khi chuyển phần để giải phóng cổng. Nếu API lỗi xem `docker compose logs api` và kiểm tra bundle. Chạy `Pop-Location` để về repo.
