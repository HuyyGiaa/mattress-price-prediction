# Hướng dẫn dựng dashboard Power BI

Dashboard có 3 trang, đọc 7 file CSV trong `data/dashboard/` (tạo bởi `notebooks/dashboard_data.ipynb`). Mỗi biểu đồ có kèm **số cần thấy** để kiểm tra. Nếu Power BI ra số khác, thường là do import sai kiểu số (xem bước 1).

| Trang | Câu hỏi |
|---|---|
| 1. Tổng quan thị trường | Giá nệm phân bố ra sao, chất liệu và thương hiệu nào đắt, rẻ? |
| 2. Mua cỡ nào, mua ở đâu | Nệm lớn hơn có đắt thêm tương ứng không, website nào rẻ hơn? |
| 3. Đánh giá mô hình | Mô hình đoán giá tốt tới đâu, sai nhiều ở nhóm nào? |

## 0. Chuẩn bị

- Máy Windows, cài **Power BI Desktop** (miễn phí, tải trong Microsoft Store).
- Copy sang máy Windows: thư mục `data/dashboard/` (7 file CSV) và file `dashboard/theme_nem.json`.
- Lưu file dashboard thành `dashboard/dashboard_gia_nem.pbix` trong repo.

## 1. Import dữ liệu

**Làm bước này trước khi import**, nếu không Power BI sẽ đọc `6.83` thành `683` (máy cài tiếng Việt dùng dấu phẩy cho số thập phân):

> File → Options and settings → Options → **Current file → Regional settings** → Locale for import: **English (United States)** → OK.

Sau đó: Home → Get data → **Text/CSV**, lần lượt chọn 7 file. Ở cửa sổ xem trước, kiểm tra File Origin là **65001: Unicode (UTF-8)** (tiếng Việt hiện đúng dấu), rồi bấm **Load**.

Kiểm tra số dòng (Data view, góc dưới trái):

| Bảng | Số dòng |
|---|---|
| products | 437 |
| mattresses | 4.438 |
| price_by_size | 1.555 |
| price_by_website | 105 |
| website_examples | 46 |
| test_predictions | 843 |
| model_comparison | 7 |

## 2. Nối bảng (Model view)

Kéo `products[link]` sang cột `link` của 3 bảng dưới. Power BI tự nhận quan hệ **1 → nhiều (1:*)**, hướng lọc **Single**:

| Từ (phía 1) | Đến (phía nhiều) |
|---|---|
| products[link] | mattresses[link] |
| products[link] | price_by_size[link] |
| products[link] | test_predictions[link] |

Nếu Power BI tự tạo thêm quan hệ khác (ví dụ theo `product_group`), xóa đi. Ba bảng `price_by_website`, `website_examples`, `model_comparison` **không nối** với bảng nào: biểu đồ dùng chúng sẽ không đổi theo bộ lọc (xem trang 2, trang 3).

## 3. Sắp xếp nhãn đúng thứ tự (Sort by column)

Ở Data view, chọn cột → Column tools → **Sort by column**:

| Cột | Sắp theo |
|---|---|
| mattresses[price_band] | price_band_order |
| price_by_size[step] | step_order |
| price_by_website[pair] | pair_order |
| test_predictions[segment] | segment_order |

## 4. Giao diện chung

- View → Themes → **Browse for themes** → chọn `theme_nem.json` (nền sáng, bảng màu đã chọn sẵn).
- Mỗi trang: tiêu đề bằng Text box ở góc trên trái, **hàng bộ lọc (Slicer) ở trên cùng**, thẻ số liệu bên dưới, biểu đồ ở giữa.
- Slicer dạng **Dropdown**, bật ô tìm kiếm cho thương hiệu. Dùng View → **Sync slicers** để bộ lọc thương hiệu, chất liệu giống nhau ở cả 3 trang.
- Mọi biểu đồ: bật Data labels nếu ít cột, tắt gridline dọc, tiêu đề ngắn theo câu hỏi.

## 5. Tạo measure

Home → **Enter data** → tạo bảng rỗng tên `_Measures`. Chọn bảng đó → New measure, dán từng công thức:

```DAX
So dong gia = COUNTROWS ( mattresses )
So san pham = DISTINCTCOUNT ( mattresses[link] )
So thuong hieu = DISTINCTCOUNT ( products[brand] )
Gia trung vi (tr) = MEDIAN ( mattresses[price_million] )
Gia m2 trung vi (tr) = MEDIAN ( products[price_per_m2_million] )

Kich thuoc tang (%) = MAX ( price_by_size[size_increase_pct] )
Gia tang (%) = MEDIAN ( price_by_size[price_increase_pct] )
So san pham so sanh = COUNTROWS ( price_by_size )
Chenh lech gia (%) = MEDIAN ( price_by_website[gap_pct] )
So dong nem so sanh = COUNTROWS ( price_by_website )

So dong test = COUNTROWS ( test_predictions )
MAE (tr) = AVERAGEX ( test_predictions, ABS ( test_predictions[error_million] ) )
MAPE (%) = AVERAGE ( test_predictions[abs_pct_error] )
Lech duoi 20% = AVERAGE ( test_predictions[within_20pct] )
R2 =
VAR m = AVERAGE ( test_predictions[actual_million] )
RETURN
    1 - DIVIDE (
        SUMX ( test_predictions, ( test_predictions[predicted_million] - test_predictions[actual_million] ) ^ 2 ),
        SUMX ( test_predictions, ( test_predictions[actual_million] - m ) ^ 2 )
    )
```

Định dạng (Measure tools): `Gia trung vi (tr)`, `MAE (tr)`, `R2`: 2 chữ số thập phân. `MAPE (%)`, các measure %: 1 chữ số. `Lech duoi 20%`: chọn kiểu **Percentage**, 0 chữ số.

---

## Trang 1. Tổng quan thị trường

**Bộ lọc:** products[brand], products[category], products[website].

| Biểu đồ | Cách dựng | Số cần thấy (chưa lọc) |
|---|---|---|
| 4 thẻ (Card) | `So dong gia`, `So san pham`, `So thuong hieu`, `Gia trung vi (tr)` | 4.438 · 437 · 32 · 5,95 |
| Phân bố giá (Clustered column) | X: mattresses[price_band]; Y: `So dong gia` | 976 · 904 · 1.225 · 538 · 472 · 323 |
| Giá theo chất liệu (Clustered bar) | Y: products[category]; X: `Gia trung vi (tr)`; Filters: category **khác** "Khác"; sắp giảm dần | Cao su 12,1 · Lò xo 7,3 · Hybrid 5,8 · Foam 4,8 · Bông ép 2,9 |
| Định vị thương hiệu (Stacked bar) | Y: products[brand]; X: `Gia m2 trung vi (tr)`; **Legend: products[brand_origin]**; Filters: products[brand_n_products] **≥ 3**; sắp giảm dần; Format → X axis → Scale type **Log** | 28 hãng, từ Tempur 37,97 đến Acb Pro 0,76 triệu/m² |

Ghi chú: ở biểu đồ thương hiệu, mỗi hãng chỉ có một giá trị `brand_origin` nên mỗi thanh chỉ có một màu: xanh là hàng Việt Nam, cam là nước ngoài, xám là cả hai. Đổi màu trong Format → Bars → Colors nếu theme gán khác.

## Trang 2. Mua cỡ nào, mua ở đâu

**Bộ lọc:** products[brand], products[category] (đồng bộ từ trang 1).

| Biểu đồ | Cách dựng | Số cần thấy (chưa lọc) |
|---|---|---|
| Giá tăng theo chiều rộng (Clustered column) | X: price_by_size[step]; Y: `Kich thuoc tang (%)` (xám) và `Gia tang (%)` (xanh); Filters: dimension = "Chiều rộng"; Tooltip: `So san pham so sanh` | 120→140: 17 / 9 · 140→160: 14 / 9 · 160→180: 12 / 11 · 180→200: 11 / 13 |
| Giá tăng theo độ dày | Như trên, Filters: dimension = "Độ dày" | 5→10: 100 / 52 · 10→15: 50 / 40 · 15→20: 33 / 31 |
| Chênh lệch giữa website (Clustered bar) | Y: price_by_website[pair]; X: `Chenh lech gia (%)`; Data labels bật; Tooltip: `So dong nem so sanh` | −12,5 (46 dòng nệm) · −5,6 (34) · −6,4 (25) |
| Ví dụ 160×200 (Table) | Cột: product_group, size, Thế Giới Nệm, Kho Nệm Tổng Hợp, Thế Giới Giường Nệm; Filters: product_group là "Dunlopillo \| elizabeth", "Dunlopillo \| marilyn", "Dunlopillo \| master o spine", "Everon \| padding" | 6 dòng; Elizabeth 46,14 · 43,26 · 44,04; Everon 5cm 2,71 · 2,54 · 2,58 |

Tách chiều rộng và độ dày thành 2 biểu đồ, vì mức tăng 100% của độ dày làm các cột chiều rộng trông rất nhỏ nếu vẽ chung.

Biểu đồ website và bảng ví dụ **không đổi theo bộ lọc** vì không nối với `products`. Để người xem không hiểu nhầm: chọn slicer → Format → **Edit interactions** → bấm biểu tượng ⦸ (None) trên hai biểu đồ này, và ghi dưới tiêu đề "Toàn bộ dữ liệu".

## Trang 3. Đánh giá mô hình

**Bộ lọc:** products[brand], products[category], test_predictions[segment].

| Biểu đồ | Cách dựng | Số cần thấy (chưa lọc) |
|---|---|---|
| 4 thẻ (Card) | `MAE (tr)`, `MAPE (%)`, `R2`, `Lech duoi 20%` | 2,20 · 25,9 · 0,72 · 53% |
| So sánh mô hình (Clustered bar) | Y: model_comparison[model]; X: mae_million (Sum); sắp tăng dần; Format → Bars → Colors → **fx**: theo is_final (1 = xanh, 0 = xám) | Đoán trung vị 6,83 · Ridge 3,40 · Gradient Boosting 3,23 · Extra Trees 3,12 · Random Forest 3,10 · SVR 2,90 · SVR (tinh chỉnh) 2,85 |
| Giá dự đoán và giá thật (Scatter) | **Values: test_predictions[row_id]**; X: actual_million (Sum); Y: predicted_million (Sum); Legend: products[category]; Tooltips: product_name, size; Format → X và Y axis → Scale type **Log**, cùng khoảng 0,4 đến 60; Analytics → **Ratio line** | 843 điểm bám quanh đường chéo |
| MAPE theo phân khúc giá (Clustered column) | X: test_predictions[segment]; Y: `MAPE (%)`; Tooltip: `So dong test`; Data labels bật | Dưới 3 tr 22,7 · 3–10 tr 26,4 · 10–30 tr 27,2 · Trên 30 tr 33,4 |
| Sản phẩm bị đoán sai nhiều nhất (Table) | Cột: product_name, `MAPE (%)`, `So dong test`; Filters: product_name → **Top N** = 10 theo `MAPE (%)`; sắp giảm dần | Dunlopillo Luxury Suite 105 · Tatana gấp 3 92 · Tatana Foam gấp 2 90 |

Ghi chú:
- Scatter phải có `row_id` ở Values, nếu không Power BI cộng dồn mọi điểm thành một.
- **Ratio line** là đường tỉ lệ trung bình giữa giá dự đoán và giá thật, gần với đường "đoán đúng" chứ không trùng hẳn. Ghi đúng như vậy khi thuyết trình.
- Biểu đồ so sánh mô hình là điểm cross-validation trên train, cố định, không đổi theo bộ lọc. Tắt tương tác như ở trang 2.
- Khi lọc hẹp (ví dụ một thương hiệu), số dòng test có thể còn rất ít, nên luôn để `So dong test` trong tooltip.

## 6. Sau khi dựng xong

1. Bỏ hết bộ lọc, đối chiếu lại các cột **Số cần thấy** ở trên.
2. Chụp mỗi trang một ảnh (hoặc File → Export → PDF), đặt vào `output/dashboard/`.
3. Gửi ảnh để chèn vào Hình 5 và cập nhật mục 4.5 của báo cáo.
4. Khi dữ liệu hoặc mô hình đổi: chạy lại `notebooks/dashboard_data.ipynb`, copy lại 7 file CSV, bấm **Refresh** trong Power BI.
