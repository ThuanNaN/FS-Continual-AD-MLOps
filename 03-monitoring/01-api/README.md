# Đọc kết quả API · 20 phút

Từ gốc repo trong môi trường monitoring đã chuẩn bị theo [README](../../README.md), chạy phần này độc lập. Chọn đúng một cách tạo bundle trong thư mục mới. Nếu đã có bundle thì bỏ qua demo.py.

~~~powershell
Push-Location ./03-monitoring/01-api
python demo.py
# Hoặc thay dòng trên bằng
# Copy-Item -Recurse "$lab/bundle" ./bundle
# Hoặc chép bundle do MLflow export vào đây
python -m uvicorn app:app --port 8000
~~~

Đợi API sẵn sàng. Mở PowerShell thứ hai ở cùng thư mục, kích hoạt lại môi trường nếu cần.

~~~powershell
Invoke-RestMethod http://127.0.0.1:8000/health
python send.py --count 1
python send.py --count 1 --factor 1.8
~~~

So sánh score và flagged. Với bundle demo, ảnh sáng hơn phải vượt ngưỡng. Kiểm tra run_id để biết bản nào đang phục vụ. Khi dùng model thật, thêm `--source "$lab/raw/test_public/good"` vào các lệnh gửi ảnh, rồi thử thư mục bad. Script lặp vòng nếu thiếu ảnh, nên dùng đủ ảnh riêng biệt khi phân tích thực tế.

**Kết thúc** nhấn Ctrl+C trong cửa sổ chạy API. Chạy `Pop-Location` để về repo.
