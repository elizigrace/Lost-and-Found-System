from collections import Counter
from pathlib import Path

from sklearn.metrics import classification_report

from matching_model import (
    DEFAULT_DB_PATH,
    DEFAULT_MODEL_PATH,
    DEFAULT_TRAINING_DATA_PATH,
    DEFAULT_VECTORIZER_PATH,
    FEATURE_NAMES,
    fit_match_model,
    load_training_examples,
    save_model_artifacts,
)


def main():
    training_examples = load_training_examples(
        db_path=DEFAULT_DB_PATH,
        training_data_path=DEFAULT_TRAINING_DATA_PATH,
    )
    if len(training_examples) < 6:
        raise SystemExit("Need at least 6 labeled examples to train the model.")

    label_counts = Counter(example["label"] for example in training_examples)
    if len(label_counts) < 2:
        raise SystemExit("Training data must include both positive and negative examples.")

    model, vectorizer, features, labels = fit_match_model(training_examples)
    predictions = model.predict(features)

    save_model_artifacts(
        model,
        vectorizer,
        model_path=DEFAULT_MODEL_PATH,
        vectorizer_path=DEFAULT_VECTORIZER_PATH,
    )

    print(f"Training examples: {len(training_examples)}")
    print(f"Label counts: {dict(label_counts)}")
    print(f"Saved model to: {Path(DEFAULT_MODEL_PATH)}")
    print(f"Saved vectorizer to: {Path(DEFAULT_VECTORIZER_PATH)}")
    print("Feature names:")
    for feature_name in FEATURE_NAMES:
        print(f" - {feature_name}")
    print("\nTraining-set report:")
    print(classification_report(labels, predictions, digits=3))


if __name__ == "__main__":
    main()
