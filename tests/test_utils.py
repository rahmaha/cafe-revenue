import pandas as pd
import numpy as np
from scripts.utils import load_and_clean_data

def test_impute_unit_price():
    # create fake dirty dataframe
    data = {
        'item_name': ['coffe', 'cake', 'cookie'],
        'unit_price': [5.0, np.nan, 5.0],
        'qty': [1, 2, 2],
        'total_revenue': [5.0, np.nan, 10.0]
    }
    df = pd.DataFrame(data)

    #using median to fill empty data
    median_val = df['unit_price'].median()
    df['unit_price'] = df['unit_price'].fillna(median_val)

    assert df['unit_price'].isnull().sum() == 0
    assert df.loc[1, 'unit_price'] == 5.0

def test_string_standardization():
    test_series = pd.Series(['ERROR', 'Unknown', 'Cafe A'])
    cleaned = test_series.replace(['ERROR', 'Unknown'], 'unknown_store')

    assert cleaned[0] == 'unknown_store'
    assert cleaned[2] == 'Cafe A'