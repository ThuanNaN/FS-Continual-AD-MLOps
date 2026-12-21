# Tạo snapshot MVTec AD 2 · 25 phút

Mở PowerShell ở gốc repo, kích hoạt môi trường theo [hướng dẫn chung](../../README.md). Mỗi lần dùng một thư mục mới bên ngoài repo để Git và cache không bị lẫn.

~~~powershell
$lab = Join-Path $env:TEMP ("lab-" + [guid]::NewGuid())
Copy-Item -Recurse ./01-dvc/02-data $lab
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

Kết thúc bằng `Pop-Location` để về repo. Giữ lại $lab cho buổi sau.
