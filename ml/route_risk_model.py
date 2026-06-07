# ml/route_risk_model.py

import numpy as np
from sklearn.ensemble import RandomForestClassifier

# Features:
# [crime_density, avg_severity, max_severity, is_night, sos_count]
X_train = np.array([
    [2, 1.5, 2, 0, 0],   # SAFE – day, low crime
    [4, 2.5, 3, 1, 0],   # MODERATE – night
    [6, 3.8, 4, 1, 1],   # UNSAFE – night + SOS
    [8, 4.5, 5, 1, 2],   # UNSAFE – high risk
])

y_train = np.array([
    0,  # SAFE
    1,  # MODERATE
    2,  # UNSAFE
    2,  # UNSAFE
])

model = RandomForestClassifier(
    n_estimators=100,
    max_depth=5,
    random_state=42
)

model.fit(X_train, y_train)


def predict_risk(features):
    """
    Returns:
    0 = SAFE
    1 = MODERATE
    2 = UNSAFE
    """
    return int(model.predict([features])[0])


def predict_probability(features):
    """
    Returns probability distribution [SAFE, MODERATE, UNSAFE]
    """
    return model.predict_proba([features])[0]
