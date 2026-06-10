import numpy as np
import pickle
import os
import pytest

def test_vectprizer_output():
    """Ensure the DictVectorizer produces the expected number of features"""
    dv_path = 'dv.pkl'

    if not os.path.exists(dv_path):
        pytest.skip('dv.pkl not found. Run training first')

    with open(dv_path, 'rb') as f:
        dv = pickle.load(f)

    sample = [{'item_name': 'coffe', 'store_location': 'in-store', 'qty': 3, 'unit_price': 3.0}]
    X = dv.transform(sample)

    assert X.shape[1] > 0
    assert isinstance(X, np.ndarray)