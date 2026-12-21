# Tự động hóa và S3 · 40 phút

Mở PowerShell ở gốc repo, kích hoạt môi trường theo [hướng dẫn chung](../../README.md). Mỗi lần dùng một thư mục mới bên ngoài repo để Git và cache không bị lẫn.

~~~powershell
$lab = Join-Path $env:TEMP ("lab-" + [guid]::NewGuid())
Copy-Item -Recurse ./01-dvc/05-s3 $lab
Push-Location $lab
git init
dvc init
~~~

Chọn **một** lệnh chuẩn bị. Đường dẫn thật trỏ vào một loại sản phẩm đã giải nén. Script lấy tối đa 64 ảnh đầu theo tên trong mỗi nhánh train/good, validation/good, test_public/good và test_public/bad. Cần ít nhất 50 ảnh validation tốt cho bài drift. Nếu thiếu, dùng demo để học cơ chế, không lấy ảnh test bù vào validation.

~~~powershell
python prepare.py demo
# Hoặc thay dòng trên bằng
# python prepare.py "D:\mvtecad2\can" --limit 100
dvc add raw
Get-Content raw.dvc
git add .
git status --short
git commit -m "Track category snapshot"
~~~

Kiểm tra Git chỉ thấy con trỏ raw.dvc và quy tắc ignore cho raw. Đổi một ảnh sẽ đổi hash thư mục. Dữ liệu gốc vẫn nằm ngoài lab.

Đọc dvc.yaml rồi dự đoán stage nào chạy. Model lấy trung bình K ảnh tốt ở kích thước 16×16, đo sai lệch tuyệt đối trung bình và đặt ngưỡng theo phân vị điểm validation. Hai tỷ lệ trên test lần lượt đo báo nhầm và phát hiện lỗi.

~~~powershell
dvc repro
dvc dag
dvc metrics show
git add .
git commit -m "Fit four-shot baseline"
dvc repro
(Get-Content params.yaml).Replace('shots: 4','shots: 1') | Set-Content -Encoding ascii params.yaml
dvc status
dvc repro
dvc metrics diff
git add .
git commit -m "Compare one-shot baseline"
~~~

Lần hai bỏ qua fit. Khi đổi shots, kiểm tra dvc.lock và ngưỡng trong bundle/model.json kể cả khi hai tỷ lệ không đổi.

Tách cache làm việc khỏi kho dùng chung. Thử phục hồi bằng clone sạch.

~~~powershell
$disk = "$lab-store"
dvc remote add --local -d disk $disk
dvc push
dvc status -c
git clone $lab "$lab-peer"
Push-Location "$lab-peer"
dvc remote add --local -d disk $disk
dvc pull
dvc repro
Get-Content metrics.json
Pop-Location
~~~

Clone chỉ có metadata và metrics. Sau pull phải thấy raw, manifest.json và bundle. Cấu hình --local chỉ có ở máy này nên máy thứ hai cần khai báo lại.

Dùng profile AWS tạm thời do giảng viên cấp, có quyền trên prefix riêng. Chỉ đưa dữ liệu được phép chia sẻ lên kho. Nếu không có tài khoản, dùng -PushTo disk để thực hành tự động hóa.

~~~powershell
$env:AWS_PROFILE = "aio-lab"
$prefix = [guid]::NewGuid().ToString()
dvc remote add --local cloud "s3://aio2026-s3/module07/$prefix"
./run.ps1 -PushTo cloud
dvc status -c -r cloud
Push-Location "$lab-peer"
dvc remote add --local cloud "s3://aio2026-s3/module07/$prefix"
dvc fetch -r cloud
dvc status -c -r cloud
Pop-Location
git rev-parse HEAD
~~~

Gửi SHA, URL remote và hướng dẫn cấp quyền riêng cho buổi 2. Để kiểm chứng tải thật, clone thêm một bản sạch, khai báo cloud như trên rồi chạy `dvc pull -r cloud`. Nếu gặp AccessDenied kiểm tra profile, bucket và prefix. Không ghi khóa vào config.

**Chạy nhanh từ bản sao mới** sau Copy-Item và Push-Location, chạy `./run.ps1` hoặc `./run.ps1 -Source D:\mvtecad2\can`. Script chỉ đọc Source khi chưa có raw, dừng ở bước lỗi và chỉ push khi chỉ định remote. Sau khi đổi dữ liệu hoặc tham số, chạy lại, kiểm tra git diff rồi commit metadata trước khi bàn giao.

Kết thúc bằng `Pop-Location` để về repo. Giữ lại $lab cho buổi sau.
