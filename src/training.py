"""Các hàm train và đánh giá mô hình dự đoán giá, dùng trong training.ipynb"""
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import (mean_absolute_error, mean_absolute_percentage_error,
                             r2_score, root_mean_squared_error)
from sklearn.pipeline import Pipeline

from src.preprocessing import FEATURES, GROUP, TARGET, build_preprocessor


def build_model(regressor):
    """Preprocessor + mô hình. Học trên log(price), dự đoán trả về đơn vị VNĐ"""
    return TransformedTargetRegressor(
        regressor=Pipeline([
            ('preprocess', build_preprocessor()),
            ('model', regressor),
        ]),
        func=np.log,
        inverse_func=np.exp,
    )


def evaluate(y_true, y_pred):
    """Các chỉ số tính trên giá VNĐ, không phải trên log"""
    return {
        'MAE (triệu)': mean_absolute_error(y_true, y_pred) / 1e6,
        'RMSE (triệu)': root_mean_squared_error(y_true, y_pred) / 1e6,
        'MAPE (%)': mean_absolute_percentage_error(y_true, y_pred) * 100,
        'Sai số trung vị (%)': np.median(np.abs(y_pred - y_true) / y_true) * 100,
        'R²': r2_score(y_true, y_pred),
    }


def cross_validate_by_product(regressor, train_df, n_splits=5, n_repeats=5):
    """
    Cross-validation trên train, mỗi sản phẩm chỉ nằm trong một fold.
    Lặp lại n_repeats lần với cách chia fold khác nhau để kết quả bớt phụ thuộc may rủi.
    Preprocessor được fit lại ở từng fold nên fold kiểm tra không bị lộ.
    """
    X, y = train_df[FEATURES + [GROUP]], train_df[TARGET]
    rows = []
    products = train_df[GROUP].unique()
    for repeat in range(n_repeats):
        shuffled = np.random.RandomState(repeat).permutation(products)
        for val_products in np.array_split(shuffled, n_splits):
            is_val = train_df[GROUP].isin(val_products)
            model = build_model(regressor).fit(X[~is_val], y[~is_val])
            rows.append(evaluate(y[is_val], model.predict(X[is_val])))
    return pd.DataFrame(rows)
