"""
Tạo các bảng dữ liệu cho dashboard Power BI, dùng trong dashboard_data.ipynb.

Mô hình dữ liệu dạng sao: bảng products (mỗi sản phẩm một dòng, khóa là link) nối tới
mattresses, price_by_size và test_predictions. Bộ lọc thương hiệu, chất liệu, website
đặt trên products nên lọc được cả ba bảng còn lại.
"""
import numpy as np
import pandas as pd

from src.preprocessing import GROUP, TARGET, add_features, add_product_group, drop_round_mattresses

WEBSITE_NAMES = {
    'vuanem': 'Vua Nệm',
    'thegioinem': 'Thế Giới Nệm',
    'khonemtonghop': 'Kho Nệm Tổng Hợp',
    'thegioigiuongnem': 'Thế Giới Giường Nệm',
}
# (nhãn, cận dưới, cận trên) theo triệu đồng; cột *_order dùng cho "Sort by column" trong Power BI
PRICE_BANDS = [('Dưới 3 tr', 0, 3), ('3–5 tr', 3, 5), ('5–10 tr', 5, 10),
               ('10–15 tr', 10, 15), ('15–25 tr', 15, 25), ('Trên 25 tr', 25, np.inf)]
SEGMENTS = [('Dưới 3 tr', 0, 3), ('3–10 tr', 3, 10), ('10–30 tr', 10, 30), ('Trên 30 tr', 30, np.inf)]
SIZE_STEPS = {
    'width': ('Chiều rộng', [(120, 140), (140, 160), (160, 180), (180, 200)]),
    'thickness': ('Độ dày', [(5, 10), (10, 15), (15, 20)]),
}
SITE_PAIRS = [('thegioigiuongnem', 'thegioinem'), ('khonemtonghop', 'thegioinem'),
              ('thegioigiuongnem', 'khonemtonghop')]


def website_of(links):
    """https://www.thegioinem.com/... → thegioinem"""
    return links.str.extract(r'//(?:www\.)?([^/.]+)', expand=False)


def label_bins(values, bins):
    """Gán nhãn khoảng và số thứ tự (để sắp xếp) cho giá theo triệu đồng"""
    edges = [b[1] for b in bins] + [bins[-1][2]]
    idx = pd.cut(values, edges, labels=False, right=False)
    return idx.map(lambda i: bins[int(i)][0]), idx + 1


def origin_group(origins):
    """Thương hiệu chỉ có hàng Việt Nam, chỉ có hàng nước ngoài, hay cả hai"""
    is_vn = origins.dropna().eq('Việt Nam')
    return 'Việt Nam' if is_vn.all() else 'Nước ngoài' if not is_vn.any() else 'Cả hai'


def market_table(clean_df):
    """Giống market_df trong eda.ipynb: bỏ nệm tròn, thêm diện tích, nhóm sản phẩm, website, giá/m²"""
    df = add_product_group(add_features(drop_round_mattresses(clean_df)))
    df['website'] = website_of(df['link'])
    df['price_per_m2'] = df[TARGET] / df['area'] / 1e6
    return df


def build_products(clean_df, market_df):
    """Bảng chiều: mỗi trang sản phẩm một dòng"""
    products = clean_df.groupby('link').agg(
        product_name=('product_name', 'first'), brand=('brand', 'first'), category=('category', 'first'),
        origin=('origin', 'first'), firmness=('firmness', 'first'), n_sizes=(TARGET, 'size'))
    products['website'] = website_of(products.index.to_series()).map(WEBSITE_NAMES)
    # Giá/m² của sản phẩm = trung vị qua các kích thước, như biểu đồ định vị thương hiệu trong EDA
    products['price_per_m2_million'] = market_df.groupby('link')['price_per_m2'].median().round(3)
    products['brand_origin'] = products['brand'].map(products.groupby('brand')['origin'].agg(origin_group))
    products['brand_n_products'] = products['brand'].map(products['brand'].value_counts())
    return products.reset_index()


def build_mattresses(clean_df):
    """Bảng giá: mỗi kích thước của mỗi sản phẩm một dòng (toàn bộ 4.438 dòng sau làm sạch)"""
    df = clean_df[['link', 'width', 'length', 'thickness', 'warranty', TARGET]].copy()
    df['size'] = df['width'].map('{:g}'.format) + '×' + df['length'].map('{:g}'.format)
    df.loc[df['width'].isna(), 'size'] = 'Nệm tròn'
    df['price_million'] = (df[TARGET] / 1e6).round(3)
    df['price_per_m2_million'] = (df[TARGET] / (df['width'] * df['length'] / 10_000) / 1e6).round(3)
    df['price_band'], df['price_band_order'] = label_bins(df['price_million'], PRICE_BANDS)
    return df


def build_price_by_size(market_df):
    """
    Mỗi dòng: một sản phẩm, một bước tăng kích thước (các kích thước khác giữ nguyên).
    Trung vị của price_increase_pct qua các sản phẩm chính là con số trong insight_price_by_size.png
    """
    rows = []
    for column, (dimension, steps) in SIZE_STEPS.items():
        same = [c for c in ['link', 'width', 'length', 'thickness'] if c != column]
        table = market_df.groupby(same + [column])[TARGET].median().unstack()
        for order, (small, big) in enumerate(steps, start=1):
            both = table[[small, big]].dropna()
            ratio = (both[big] / both[small]).groupby(level='link').median()
            rows.append(pd.DataFrame({
                'link': ratio.index, 'dimension': dimension, 'step': f'{small:g} → {big:g} cm',
                'step_order': order + (0 if column == 'width' else 10),
                'size_increase_pct': round((big / small - 1) * 100, 1),
                'price_increase_pct': ((ratio.to_numpy() - 1) * 100).round(2)}))
    return pd.concat(rows, ignore_index=True)


def build_price_by_website(market_df):
    """
    Mỗi dòng: một dòng nệm có tên, một cặp website. gap_pct là trung vị chênh lệch qua các kích thước chung,
    âm nghĩa là site_a rẻ hơn. Trung vị của gap_pct theo cặp là con số trong insight_price_by_website.png
    """
    named = market_df[~market_df[GROUP].str.contains('không có tên dòng')]
    by_site = named.groupby([GROUP, 'width', 'length', 'thickness', 'website'])[TARGET].median().unstack()
    brands = named.groupby(GROUP)[['brand', 'category']].first()
    rows = []
    for order, (a, b) in enumerate(SITE_PAIRS, start=1):
        both = by_site[[a, b]].dropna()
        gap = ((both[a] / both[b]).groupby(level=0).median() - 1) * 100
        rows.append(pd.DataFrame({
            GROUP: gap.index, 'brand': brands.loc[gap.index, 'brand'].to_numpy(),
            'category': brands.loc[gap.index, 'category'].to_numpy(),
            'pair': f'{WEBSITE_NAMES[a]} so với {WEBSITE_NAMES[b]}', 'pair_order': order,
            'site_a': WEBSITE_NAMES[a], 'site_b': WEBSITE_NAMES[b],
            'n_sizes': both.groupby(level=0).size().loc[gap.index].to_numpy(),
            'gap_pct': gap.round(2).to_numpy()}))
    return pd.concat(rows, ignore_index=True)


def build_website_examples(market_df, width=160, length=200):
    """Giá cùng một dòng nệm, cùng kích thước ở cả ba website bán chung (bảng ví dụ ở trang 2)"""
    sites = ['thegioinem', 'khonemtonghop', 'thegioigiuongnem']
    named = market_df[~market_df[GROUP].str.contains('không có tên dòng')
                      & market_df['width'].eq(width) & market_df['length'].eq(length)]
    table = named.groupby([GROUP, 'thickness', 'website'])[TARGET].median().unstack()
    table = table[sites].dropna().div(1e6).round(2).rename(columns=WEBSITE_NAMES).reset_index()
    table['size'] = f'{width}×{length}×' + table['thickness'].map('{:g}'.format)
    return table[[GROUP, 'size'] + [WEBSITE_NAMES[s] for s in sites]]


def build_test_predictions(model, test_df):
    """Giá thật, giá dự đoán và sai số của mô hình cuối trên từng dòng test"""
    predicted = model.predict(test_df)
    df = test_df[['link', 'product_name', GROUP, 'width', 'length', 'thickness']].copy()
    df.insert(0, 'row_id', range(1, len(df) + 1))   # scatter trong Power BI cần mỗi điểm một khóa riêng
    df['size'] = df['width'].map('{:g}'.format) + '×' + df['length'].map('{:g}'.format)
    df['actual_million'] = (test_df[TARGET] / 1e6).round(3)
    df['predicted_million'] = (predicted / 1e6).round(3)
    df['error_million'] = (df['predicted_million'] - df['actual_million']).round(3)
    abs_pct_error = np.abs(predicted - test_df[TARGET]) / test_df[TARGET] * 100
    df['abs_pct_error'] = abs_pct_error.round(2)
    df['within_20pct'] = (abs_pct_error < 20).astype(int)   # so trước khi làm tròn
    df['segment'], df['segment_order'] = label_bins(df['actual_million'], SEGMENTS)
    return df
