# FS-Continual-AD-MLOps

## Module 07 · MVTec AD 2

Ba buổi thực hành 150 phút. Mỗi phần chứa toàn bộ code cần thiết cho bước đó. Hãy dự đoán kết quả trước khi chạy, so với phần trước rồi chỉ ra thành phần vừa thêm. Khi ôn tập có thể mở thẳng phần 05.

| Ngày | Các phần theo thứ tự | Sản phẩm |
|---|---|---|
| 11/01/2027 | [Git](01-dvc/01-git) → [Dữ liệu](01-dvc/02-data) → [Fit](01-dvc/03-fit) → [Local](01-dvc/04-local) → [S3](01-dvc/05-s3) | Git SHA của lab, DVC remote, model và reference |
| 18/01/2027 | [Đặc tả MLflow cho người triển khai](02-mlflow) | Run, model version, bundle đã kiểm tra |
| 25/01/2027 | [API](03-monitoring/01-api) → [Prometheus](03-monitoring/02-metrics) → [Grafana](03-monitoring/03-dashboard) → [Loki](03-monitoring/04-logs) → [Evidently](03-monitoring/05-drift) | Dashboard, truy vết request và báo cáo drift |

## Chuẩn bị trước giờ học

Dùng PowerShell 7, Git đã cấu hình tên và email, Python 3.12. Mở terminal ở gốc repo. Tách hai môi trường để có thể dạy độc lập. Cài Docker Desktop với Linux containers và Compose v2 cho phần 02–05 monitoring. Tải trước image bằng cách chạy thử từng phần trước giờ dạy.

~~~powershell
python -m venv .venv-dvc
./.venv-dvc/Scripts/Activate.ps1
python -m pip install -r 01-dvc/requirements.txt
dvc version
deactivate

python -m venv .venv-monitor
./.venv-monitor/Scripts/Activate.ps1
python -m pip install -r 03-monitoring/05-drift/requirements.txt
docker compose version
~~~

Mở terminal mới thì kích hoạt lại đúng môi trường theo buổi. Với ảnh thật, tải [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2) theo điều kiện của nhà cung cấp, giải nén một category và kiểm tra các split theo [phần dữ liệu](01-dvc/02-data). Không commit ảnh hay thông tin xác thực. Chế độ demo sinh ảnh tại chỗ, chỉ dùng kiểm tra luồng.

## Chạy xuyên suốt khi chưa có MLflow

Trong môi trường DVC, làm theo chế độ chạy nhanh ở [05-s3](01-dvc/05-s3), ghi lại đường dẫn tuyệt đối của $lab. Không cần tài khoản S3 để chạy local. Sau khi về gốc repo, đổi môi trường rồi chạy các lệnh sau trong cùng terminal.

~~~powershell
deactivate
./.venv-monitor/Scripts/Activate.ps1
Push-Location ./03-monitoring/05-drift
$env:BUNDLE = "$lab/bundle"
python -m unittest -q
python -m uvicorn app:app --port 8000
~~~

Trong terminal khác ở gốc repo, kích hoạt môi trường monitoring và đặt $lab về đường dẫn đã ghi. Gửi ảnh bằng lệnh dưới đây.

~~~powershell
python ./03-monitoring/05-drift/send.py --source "$lab/raw/validation/good"
python ./03-monitoring/05-drift/send.py --source "$lab/raw/validation/good" --factor 1.8
~~~

Xem http://localhost:8000/report sau mỗi đợt. Dùng lại validation chỉ để minh họa đối chứng. Khi đo thật cần một luồng ảnh độc lập. Nếu không có Loki, lỗi gửi log được đếm riêng. Dừng API bằng Ctrl+C, chạy Remove-Item Env:BUNDLE rồi Pop-Location. Với Compose hãy chép bundle vào thư mục phần học như README hướng dẫn.

## Phạm vi bài học

Theo vòng đời dữ liệu, tracking và drift trong báo cáo FS-CAD. Thay backbone DINOv2 bằng prototype ảnh xám chạy CPU cho bài thực hành. KS đo brightness và score, không đo embedding CLS. Đây là bài thực hành về vận hành, không tái lập kết quả nghiên cứu. Sau khi hoàn thành buổi 2, gom detector.py thành thư viện chung và giữ kiểm thử tương thích bundle trước khi đổi model.
