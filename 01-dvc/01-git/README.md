# Git giữ gì khi dữ liệu đổi? · 20 phút

Mở PowerShell ở gốc repo, kích hoạt môi trường theo [hướng dẫn chung](../../README.md). Mỗi lần dùng một thư mục mới bên ngoài repo để Git và cache không bị lẫn.

~~~powershell
$lab = Join-Path $env:TEMP ("lab-" + [guid]::NewGuid())
Copy-Item -Recurse ./01-dvc/01-git $lab
Push-Location $lab
git init
dvc init
~~~

~~~powershell
python seed.py v1
dvc add sample.txt
git add .
git commit -m "Record v1"
git tag sample-v1
python seed.py v2
dvc status
dvc add sample.txt
git diff sample.txt.dvc
git add sample.txt.dvc
git commit -m "Record v2"
git switch --detach sample-v1
Get-Content sample.txt
dvc checkout
Get-Content sample.txt
git switch -
dvc checkout
~~~

Git đổi con trỏ, nên trước checkout vẫn đọc v2. DVC dùng hash lấy v1 từ cache. Sau khi quay lại nhánh chính phải đọc được v2.

Kết thúc bằng `Pop-Location` để về repo. Giữ lại $lab cho buổi sau.
