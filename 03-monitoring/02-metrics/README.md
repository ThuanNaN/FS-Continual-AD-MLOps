# Đo lưu lượng và độ trễ · 30 phút

Từ gốc repo trong môi trường monitoring đã chuẩn bị theo [README](../../README.md), chạy phần này độc lập. Chọn đúng một cách tạo bundle trong thư mục mới. Nếu đã có bundle thì bỏ qua demo.py.

~~~powershell
Push-Location ./03-monitoring/02-metrics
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

**Kết thúc** chạy `docker compose down` trước khi chuyển phần để giải phóng cổng. Nếu API lỗi xem `docker compose logs api` và kiểm tra bundle. Chạy `Pop-Location` để về repo.
