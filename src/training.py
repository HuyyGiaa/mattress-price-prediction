"""Các hàm train và đánh giá mô hình dự đoán giá, dùng trong training.ipynb"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import (mean_absolute_error, mean_absolute_percentage_error,
                             r2_score, root_mean_squared_error)
from sklearn.model_selection import ParameterGrid
from sklearn.pipeline import Pipeline

from src.preprocessing import GROUP, TARGET, build_preprocessor


def build_model(regressor, preprocessor=None):
    """Preprocessor (mặc định là bộ đã chốt) + mô hình. Học trên log(price), dự đoán trả về đơn vị VNĐ"""
    return TransformedTargetRegressor(
        regressor=Pipeline([
            ('preprocess', preprocessor if preprocessor is not None else build_preprocessor()),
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


def product_folds(train_df, seeds, n_splits=5):
    """Danh sách các phần kiểm tra. Mỗi seed là một cách chia sản phẩm thành n_splits phần"""
    products = train_df[GROUP].unique()
    return [val_products for seed in seeds
            for val_products in np.array_split(np.random.RandomState(seed).permutation(products), n_splits)]


def cross_validate_by_product(regressor, train_df, n_splits=5, n_repeats=5, preprocessor=None):
    """
    Cross-validation trên train, mỗi sản phẩm chỉ nằm trong một fold.
    Lặp lại n_repeats lần với cách chia fold khác nhau để kết quả bớt phụ thuộc may rủi.
    Preprocessor được fit lại ở từng fold nên fold kiểm tra không bị lộ.
    """
    y = train_df[TARGET]

    def score(val_products):
        is_val = train_df[GROUP].isin(val_products)
        model = clone(build_model(regressor, preprocessor)).fit(train_df[~is_val], y[~is_val])
        return evaluate(y[is_val], model.predict(train_df[is_val]))

    folds = product_folds(train_df, seeds=range(n_repeats), n_splits=n_splits)
    return pd.DataFrame(Parallel(n_jobs=-1)(delayed(score)(f) for f in folds))


def tune(regressor, grid, train_df, seeds=(100, 101, 102)):
    """
    Thử mọi tổ hợp tham số trong grid, trả về điểm trung bình của từng tổ hợp, MAE thấp nhất đứng đầu.
    seeds khác với cross_validate_by_product để không chọn và chấm tham số trên cùng một cách chia.
    """
    def prepare(val_products):
        is_val = train_df[GROUP].isin(val_products)
        fit_df, val_df = train_df[~is_val], train_df[is_val]
        preprocessor, y_fit = build_preprocessor(), np.log(fit_df[TARGET])
        return preprocessor.fit_transform(fit_df, y_fit), y_fit, preprocessor.transform(val_df), val_df[TARGET]

    def score(params, fold):
        X_fit, y_fit, X_val, y_val = fold
        model = clone(regressor).set_params(**params).fit(X_fit, y_fit)
        return {'params': params, **evaluate(y_val, np.exp(model.predict(X_val)))}

    folds = [prepare(v) for v in product_folds(train_df, seeds)]
    scores = pd.DataFrame(Parallel(n_jobs=-1)(
        delayed(score)(params, fold) for params in ParameterGrid(grid) for fold in folds))
    scores['key'] = scores['params'].astype(str)
    return (scores.groupby('key').agg({'params': 'first', **{c: 'mean' for c in scores.columns[1:-1]}})
            .sort_values('MAE (triệu)').reset_index(drop=True))
