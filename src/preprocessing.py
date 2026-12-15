"""
Các hàm tiền xử lý và tạo feature cho bài toán dự đoán giá nệm.

Thứ tự gọi trong preprocessing.ipynb:
    drop_round_mattresses → add_features → add_product_group
    → split_by_product → build_preprocessor (chỉ fit trên train)
"""
import re
import unicodedata

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.validation import check_is_fitted

TARGET = 'price'
GROUP = 'product_group'
NUMERIC_FEATURES = ['thickness', 'width', 'length', 'warranty',
                    'area', 'volume', 'n_materials']
BINARY_FEATURES = ['is_foldable']
CATEGORICAL_FEATURES = ['brand', 'material_type', 'firmness']
FEATURES = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES

# Từ chỉ mô tả chất liệu, độ cứng, công nghệ, quảng cáo: không giúp nhận ra dòng sản phẩm.
# Bản Firm và Medium của một dòng thường cùng giá nên được coi là một sản phẩm.
GENERIC_WORDS = set("""
    nem dem topper cao su thien nhien nhan tao tong hop non bong ep gon foam mousse
    lo xo tui doc lap lien ket normablock tron da tang deo cuon xo dua lot ket hop
    vai gam tricat cotton satin lua tencel xop boc khung vien mat lo mau trang
    gap thang vung zone day cm moi new the he cap nhap khau chinh hang phien ban gioi han
    mua online giam gia lon khuyen mai khung sau soc tiet kiem xa kho
    cong nghe nano khang khuan than hoat tinh gel xanh mat lam lanh chay thong hoi
    trai tim doi antivirus tu nang do toi uu co the cau truc dang vom thong minh
    chuyen dung cho khach san sieu massa em nhu y me ly bh nam va voi
    can bang luc trong toan dien thich tuong firm medium plush soft
""".split())

# Cùng một tên dòng nhưng mỗi website viết một kiểu
NAME_ALIASES = {
    r"\bl\s?['’′]?\s?a\s?dome\b": 'ladome',
    r'\baloe lux\b': 'aloelux',
    r'\bhappygold\b': 'happy gold',
    r'\bfive zone\b': '5zone',
    r'\bvai cool\b': ' ',
    r'\btitanium\b': 'eufiber advanced',   # Kim Cương: trùng giá ở cả 21 kích thước chung
    r'\b(latex world \w+) fresh\b': r'\1',
}


def drop_round_mattresses(df):
    """Bỏ nệm tròn: chỉ có đường kính nên không có width và length"""
    return df.dropna(subset=['width', 'length']).reset_index(drop=True)


def add_features(df):
    """Tạo feature mới. Mỗi dòng chỉ dùng dữ liệu của chính nó nên gọi trước split được"""
    df = df.copy()
    df['area'] = df['width'] * df['length'] / 10_000        # cm² → m²
    df['volume'] = df['area'] * df['thickness'] / 100       # m³
    df['n_materials'] = df['material_type'].str.count(r'\+') + 1
    df['is_foldable'] = df['product_name'].str.contains('gấp|fold', case=False).astype(int)
    return df


def remove_accents(text):
    """"Nệm Đồng Phú" → "nem dong phu" """
    text = unicodedata.normalize('NFD', str(text).lower().replace('đ', 'd'))
    return ''.join(c for c in text if unicodedata.category(c) != 'Mn')


def product_key(product_name, brand):
    """
    Rút tên sản phẩm về brand + tên dòng, để cùng một nệm ở các website có cùng khóa:
        "Nệm lò xo Dunlopillo Spine-O-Master"          → "Dunlopillo | master o spine"
        "Spine O Master - Nệm Lò Xo Normablock ..."    → "Dunlopillo | master o spine"
    Tên không có dòng sản phẩm ("Nệm bông ép Edena") được gom chung một nhóm theo brand.
    """
    name = remove_accents(product_name)
    for pattern, alias in NAME_ALIASES.items():
        name = re.sub(pattern, alias, name)
    name = re.sub(r'\d+\s*%', ' ', name)                          # giảm 30%
    name = re.sub(r'\d+(?:[./x]\d+)*\s*cm\b', ' ', name)          # dày 5/10/15cm
    name = re.sub(r"(\d+)\s*['’′]?\s*zone\b", r' \1zone ', name)  # 5'Zone, 5 Zone → 5zone

    brand_words = set(re.findall(r'\w+', remove_accents(brand)))
    words = set(re.findall(r'\d+\.\d+|[a-z0-9]+', name)) - brand_words - GENERIC_WORDS
    words = {w for w in words if not w.isdigit()}
    if len(words) > 1:
        # "Aloelux 5 Zone" và "Aloelux" là một dòng
        words = {w for w in words if not re.fullmatch(r'\d+zone', w)}
    return f"{brand} | {' '.join(sorted(words)) or '(không có tên dòng)'}"


def add_product_group(df):
    """Thêm cột product_group, dùng để chia dữ liệu chứ không đưa vào model"""
    df = df.copy()
    df[GROUP] = [product_key(n, b) for n, b in zip(df['product_name'], df['brand'])]
    return df


def split_by_product(df, test_size=0.2, random_state=42):
    """
    Chia train/test sao cho mọi dòng của một sản phẩm nằm cùng một bên,
    đồng thời giữ tỉ lệ các khoảng giá tương đương nhau ở hai bên.
    """
    price_bins = pd.qcut(df[TARGET], 5, labels=False)
    splitter = StratifiedGroupKFold(n_splits=round(1 / test_size), shuffle=True,
                                    random_state=random_state)
    train_idx, test_idx = next(splitter.split(df, price_bins, groups=df[GROUP]))
    return df.iloc[train_idx].reset_index(drop=True), df.iloc[test_idx].reset_index(drop=True)


class RareCategoryGrouper(BaseEstimator, TransformerMixin):
    """
    Gộp giá trị có ít hơn min_products sản phẩm thành "Khác", ô trống thành "Không xác định".
    Đếm theo sản phẩm chứ không theo dòng, vì một sản phẩm có thể có hàng chục kích thước.
    Giá trị chưa từng thấy khi fit cũng thành "Khác".
    """
    def __init__(self, columns, group_col=GROUP, min_products=5):
        self.columns = columns
        self.group_col = group_col
        self.min_products = min_products

    def fit(self, X, y=None):
        self.kept_ = {}
        for col in self.columns:
            n_products = X[self.group_col].groupby(X[col].fillna('Không xác định')).nunique()
            self.kept_[col] = set(n_products[n_products >= self.min_products].index)
        return self

    def transform(self, X):
        check_is_fitted(self)
        out = X[self.columns].fillna('Không xác định')
        for col in self.columns:
            out[col] = out[col].where(out[col].isin(self.kept_[col]), 'Khác')
        return out

    def get_feature_names_out(self, input_features=None):
        return list(self.columns)


def build_preprocessor(min_products=5):
    """Điền thiếu + scale cho cột số, gộp nhóm hiếm + One-hot cho cột phân loại. CHỈ fit trên train"""
    numeric = Pipeline([
        ('impute', SimpleImputer(strategy='median')),
        ('scale', StandardScaler()),
    ])
    categorical = Pipeline([
        ('group_rare', RareCategoryGrouper(CATEGORICAL_FEATURES, min_products=min_products)),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    return ColumnTransformer([
        ('num', numeric, NUMERIC_FEATURES),
        ('bin', 'passthrough', BINARY_FEATURES),
        ('cat', categorical, CATEGORICAL_FEATURES + [GROUP]),
    ], verbose_feature_names_out=False)
