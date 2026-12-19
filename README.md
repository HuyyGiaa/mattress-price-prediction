# 🛏️ Phân tích và dự đoán giá nệm (Mattress Price Prediction)

![Python Version](https://img.shields.io/badge/python-3.10-blue)

Đồ án môn Phân tích dữ liệu (DS111.R12): phân tích giá nệm niêm yết trên 4 website bán lẻ tại Việt Nam và dự đoán giá của một tấm nệm từ kích thước, độ dày, chất liệu, thương hiệu, độ cứng và bảo hành.

## 📖 1. Kết quả chính
* **Dữ liệu:** tự thu thập bằng Selenium từ *Vua Nệm, Thế Giới Nệm, Kho Nệm Tổng Hợp, Thế Giới Giường Nệm*; sau làm sạch còn 4.438 dòng giá của 437 sản phẩm, 32 thương hiệu.
* **Thị trường:**
  * Thương hiệu tạo khoảng cách giá lớn nhất: tính theo m², Tempur đắt gấp khoảng 50 lần Acb Pro.
  * Giá không tăng tương ứng với kích thước: từ 1m2 lên 1m6 diện tích tăng 33% nhưng giá chỉ tăng 19%.
  * Cùng một tấm nệm, Thế Giới Giường Nệm rẻ hơn Thế Giới Nệm khoảng 12,5%.
* **Mô hình:** so sánh Ridge, Random Forest, Extra Trees, Gradient Boosting và SVR, chia train/test theo dòng sản phẩm. SVR sau tinh chỉnh đạt **MAE 2,20 triệu đồng, MAPE 25,9%, R² = 0,72** trên các sản phẩm chưa từng thấy.
* **Dashboard:** 3 trang Power BI (tổng quan thị trường, chọn cỡ và nơi mua, đánh giá mô hình).

## 🛠️ 2. Công nghệ sử dụng
* **Thu thập dữ liệu:** `Selenium`
* **Xử lý & học máy:** `pandas`, `NumPy`, `scikit-learn`
* **Trực quan hóa:** `Matplotlib`, `Seaborn`, Power BI
* **Môi trường:** Python 3.10, Jupyter Notebook

## 📂 3. Cấu trúc thư mục

```text
mattress-price-prediction/
├── crawlers/                 # Các script thu thập dữ liệu từ 4 website
├── data/
│   ├── raw/                  # Dữ liệu gốc thu thập từ web (.json)
│   ├── processed/            # Dữ liệu sau làm sạch (mattresses_clean.csv)
│   ├── final/                # Tập train/test cho mô hình
│   └── dashboard/            # 7 bảng CSV cho dashboard Power BI
├── models/
│   └── price_model.joblib    # Mô hình cuối (pipeline tiền xử lý + SVR)
├── notebooks/                # Chạy theo thứ tự dưới đây
│   ├── cleaning.ipynb        # Làm sạch dữ liệu
│   ├── eda.ipynb             # EDA thị trường, chọn cột
│   ├── preprocessing.ipynb   # Tạo đặc trưng, chia train/test
│   ├── eda_features.ipynb    # Kiểm tra và thử nghiệm đặc trưng
│   ├── training.ipynb        # So sánh, tinh chỉnh và lưu mô hình
│   └── dashboard_data.ipynb  # Xuất dữ liệu cho dashboard
├── src/                      # Code dùng chung cho các notebook
│   ├── cleaning.py           # Làm sạch dữ liệu
│   ├── data_loader.py        # Tải dữ liệu
│   ├── data_quality.py       # Kiểm tra chất lượng dữ liệu
│   ├── preprocessing.py      # Tạo đặc trưng, chia dữ liệu, mã hóa
│   ├── training.py           # Train và đánh giá mô hình
│   └── dashboard.py          # Tạo bảng cho dashboard
├── dashboard/                # Hướng dẫn dựng Power BI, theme, bản xem trước
├── output/                   # Biểu đồ xuất ra từ các notebook
├── codebook.csv              # Từ điển dữ liệu
├── README.md
└── requirements.txt
```

## ⚙️ 4. Cài đặt và chạy

Yêu cầu Python 3.10.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Mở các notebook trong `notebooks/` và chạy theo thứ tự ở mục 3. Mỗi notebook đọc kết quả của notebook trước, nên có thể bắt đầu từ bất kỳ bước nào vì dữ liệu trung gian đã có sẵn trong `data/`.

Dựng dashboard: xem `dashboard/HUONG_DAN_POWER_BI.md` (cần Power BI Desktop trên Windows).

## 🧠 5. Phương pháp
* **Chia dữ liệu theo sản phẩm:** một tấm nệm có nhiều kích thước và có thể bán trên nhiều website, nên các trang sản phẩm được gom thành 274 nhóm theo thương hiệu và tên dòng nệm rồi chia 80/20 theo nhóm, để mô hình luôn được chấm trên sản phẩm chưa từng thấy.
* **Đặc trưng:** kích thước, diện tích, thể tích, bảo hành, cột có/không cho từng vật liệu, One-hot cho thương hiệu (gộp hãng hiếm thành "Khác") và độ cứng, cùng mức giá trung bình của thương hiệu (target encoding có làm trơn, tính chéo để tránh rò rỉ).
* **Đánh giá:** cross-validation theo nhóm sản phẩm (5 phần, lặp 5 lần), mô hình học trên log(giá); tập test chỉ dùng để chấm mô hình cuối.

## 👨‍💻 6. Tác giả
* **Nguyễn Nho Bảo Huy** - GitHub: [@nnbhuy-dev](https://github.com/nnbhuy-dev)
* **Bùi Đức Gia Huy** - GitHub: [@HuyyGiaa](https://github.com/HuyyGiaa)
