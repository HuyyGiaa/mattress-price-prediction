"""
Các hàm KIỂM TRA chất lượng dữ liệu, dùng trong cleaning.ipynb.
Không hàm nào ở đây xóa hay sửa dữ liệu. Hàm xử lý nằm ở src/cleaning.py.

Các hàm nhận bảng sau khi tách biến thể (flatten_dataset), khi cột `size` và
`thickness` vẫn còn là nhãn gốc lúc crawl.
"""
import re

import numpy as np
import pandas as pd

from src.cleaning import parse_size


def price_per_m2(df):
    """Giá trên mỗi m², để so sánh được các nệm khác kích thước"""
    sizes = pd.DataFrame(df['size'].map(parse_size).tolist(), index=df.index, dtype=float)
    return df['price'] / (sizes[0] * sizes[1] / 10_000)


def low_outliers_by_group(values, groups, k=1.5):
    """Đánh dấu giá trị thấp bất thường trong từng nhóm (quy tắc IQR trên thang log)"""
    log_values = np.log10(values)
    q1 = log_values.groupby(groups).transform(lambda s: s.quantile(0.25))
    q3 = log_values.groupby(groups).transform(lambda s: s.quantile(0.75))
    return log_values < q1 - k * (q3 - q1)


def is_plain_thickness(labels):
    """True nếu nhãn chỉ gồm một con số và đơn vị, ví dụ "10", "7.5cm", "9-cm" """
    return labels.astype(str).str.fullmatch(
        r'\s*\d+(?:[.,]\d+)?\s*-?\s*(?:cm)?\s*', case=False
    )


def first_number(labels):
    """Số đầu tiên trong nhãn gốc, chưa qua xử lý: "7-5cm" → 7, "75cm" → 75"""
    return labels.astype(str).str.replace(',', '.').str.extract(
        r'(\d+\.?\d*)', expand=False
    ).astype(float)


def thickness_from_name(name):
    """Đọc "dày 41cm" trong tên sản phẩm; bỏ qua tên ghi nhiều mức như "dày 5/10/15cm" """
    match = re.search(r'dày\s*(\d+(?:[.,]\d+)?)\s*cm', str(name), flags=re.IGNORECASE)
    return float(match.group(1).replace(',', '.')) if match else None


def variation_skus(dataset):
    """Bảng tra mã SKU theo link, kích thước và nhãn độ dày gốc"""
    rows = [
        {'link': product['link'], 'size': var.get('size'),
         'thickness': var.get('thickness'), 'sku': var.get('sku')}
        for _, product in dataset.iterrows() for var in product['variations']
    ]
    return pd.DataFrame(rows).drop_duplicates(['link', 'size', 'thickness'])


def same_price_pairs(train_df, test_df, group_col='product_group', min_common=3, min_same=0.6):
    """
    Tìm cặp sản phẩm cùng brand, một ở train một ở test, có giá trùng nhau (lệch dưới 0.5%)
    ở phần lớn kích thước chung. Đó có thể là một nệm bị tách thành hai nhóm khi chia dữ liệu.
    """
    keys = ['brand', 'width', 'length', 'thickness']
    train, test = (df.groupby([group_col] + keys)['price'].median().reset_index()
                   for df in (train_df, test_df))
    pairs = train.merge(test, on=keys, suffixes=('_train', '_test'))
    pairs['same'] = (pairs['price_train'] / pairs['price_test'] - 1).abs() < 0.005
    result = pairs.groupby([f'{group_col}_train', f'{group_col}_test'])['same'].agg(
        so_kich_thuoc_chung='size', ti_le_trung_gia='mean').reset_index()
    return result[(result['so_kich_thuoc_chung'] >= min_common)
                  & (result['ti_le_trung_gia'] >= min_same)]
