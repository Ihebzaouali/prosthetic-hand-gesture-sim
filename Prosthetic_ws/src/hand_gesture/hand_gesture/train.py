"""ros2 run hand_gesture train --data gestures.csv --out gesture_model.joblib"""
import argparse

import joblib
import pandas as pd
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='gestures.csv')
    ap.add_argument('--out', default='gesture_model.joblib')
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    X, y = df.drop(columns='label').values, df['label'].values
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
    clf = make_pipeline(StandardScaler(),
                        MLPClassifier((64, 32), max_iter=500, random_state=0))
    clf.fit(Xtr, ytr)
    print(classification_report(yte, clf.predict(Xte)))
    clf.fit(X, y)                       # final model on all data
    joblib.dump(clf, args.out)
    print('saved', args.out, '| classes:', list(clf.classes_))


if __name__ == '__main__':
    main()
