import json
import pickle
import random
import sqlite3
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "database.db"
DEFAULT_MODEL_PATH = BASE_DIR / "model.pkl"
DEFAULT_VECTORIZER_PATH = BASE_DIR / "vectorizer.pkl"
DEFAULT_TRAINING_DATA_PATH = BASE_DIR / "training_data" / "match_examples.json"

FEATURE_NAMES = [
    "combined_similarity",
    "name_similarity",
    "description_similarity",
    "token_overlap",
    "category_match",
    "color_match",
    "location_match",
    "exact_name_match",
    "category_mismatch",
    "color_mismatch",
    "location_mismatch",
]


def item_value(item, key, default=""):
    if item is None:
        return default
    if isinstance(item, dict):
        return item.get(key, default)
    try:
        value = item[key]
    except (KeyError, IndexError, TypeError):
        return default
    return default if value is None else value


def normalized(value):
    return " ".join((value or "").strip().lower().split())


def tokenize(value):
    return set(token for token in normalized(value).replace("/", " ").replace("-", " ").split() if token)


def serialize_item_text(item):
    item_name = item_value(item, "item_name", "")
    category = item_value(item, "category", "")
    description = item_value(item, "description", "")
    color = item_value(item, "color", "")
    location = item_value(item, "location", "")
    return " ".join(
        part
        for part in [
            item_name,
            item_name,
            category,
            category,
            description,
            color,
            location,
        ]
        if part
    ).strip()


def text_similarity(left_text, right_text, vectorizer):
    if not normalized(left_text) or not normalized(right_text):
        return 0.0
    matrix = vectorizer.transform([left_text, right_text])
    return float(cosine_similarity(matrix[0], matrix[1])[0][0])


def token_overlap_ratio(left_text, right_text):
    left_tokens = tokenize(left_text)
    right_tokens = tokenize(right_text)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def exact_match(left_value, right_value):
    left_norm = normalized(left_value)
    right_norm = normalized(right_value)
    return float(bool(left_norm and right_norm and left_norm == right_norm))


def mismatch_flag(left_value, right_value):
    left_norm = normalized(left_value)
    right_norm = normalized(right_value)
    return float(bool(left_norm and right_norm and left_norm != right_norm))


def sequence_similarity(left_value, right_value):
    left_norm = normalized(left_value)
    right_norm = normalized(right_value)
    if not left_norm or not right_norm:
        return 0.0
    return SequenceMatcher(None, left_norm, right_norm).ratio()


def build_feature_vector(left_item, right_item, vectorizer):
    combined_left = serialize_item_text(left_item)
    combined_right = serialize_item_text(right_item)
    return np.array(
        [
            text_similarity(combined_left, combined_right, vectorizer),
            sequence_similarity(item_value(left_item, "item_name", ""), item_value(right_item, "item_name", "")),
            text_similarity(item_value(left_item, "description", ""), item_value(right_item, "description", ""), vectorizer),
            token_overlap_ratio(combined_left, combined_right),
            exact_match(item_value(left_item, "category", ""), item_value(right_item, "category", "")),
            exact_match(item_value(left_item, "color", ""), item_value(right_item, "color", "")),
            exact_match(item_value(left_item, "location", ""), item_value(right_item, "location", "")),
            exact_match(item_value(left_item, "item_name", ""), item_value(right_item, "item_name", "")),
            mismatch_flag(item_value(left_item, "category", ""), item_value(right_item, "category", "")),
            mismatch_flag(item_value(left_item, "color", ""), item_value(right_item, "color", "")),
            mismatch_flag(item_value(left_item, "location", ""), item_value(right_item, "location", "")),
        ],
        dtype=float,
    )


def build_feature_matrix(pairs, vectorizer):
    return np.vstack([build_feature_vector(left_item, right_item, vectorizer) for left_item, right_item in pairs])


def heuristic_match_score(left_item, right_item):
    left_name = normalized(item_value(left_item, "item_name", ""))
    right_name = normalized(item_value(right_item, "item_name", ""))
    category_match = exact_match(item_value(left_item, "category", ""), item_value(right_item, "category", ""))
    color_match = exact_match(item_value(left_item, "color", ""), item_value(right_item, "color", ""))
    location_match = exact_match(item_value(left_item, "location", ""), item_value(right_item, "location", ""))
    category_mismatch = mismatch_flag(item_value(left_item, "category", ""), item_value(right_item, "category", ""))

    fallback_vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    corpus = [
        serialize_item_text(left_item),
        serialize_item_text(right_item),
        item_value(left_item, "description", ""),
        item_value(right_item, "description", ""),
    ]
    try:
        fallback_vectorizer.fit([text for text in corpus if normalized(text)])
        base_similarity = text_similarity(serialize_item_text(left_item), serialize_item_text(right_item), fallback_vectorizer)
        description_similarity = text_similarity(
            item_value(left_item, "description", ""),
            item_value(right_item, "description", ""),
            fallback_vectorizer,
        )
    except ValueError:
        base_similarity = 0.0
        description_similarity = 0.0

    score = (
        base_similarity * 0.42
        + description_similarity * 0.18
        + sequence_similarity(item_value(left_item, "item_name", ""), item_value(right_item, "item_name", "")) * 0.18
        + category_match * 0.12
        + color_match * 0.05
        + location_match * 0.05
    )
    if left_name and right_name and left_name == right_name:
        score += 0.08
    if category_mismatch:
        score -= 0.18
    return max(0.0, min(0.99, score))


def load_seed_examples(training_data_path=DEFAULT_TRAINING_DATA_PATH):
    path = Path(training_data_path)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def rows_to_items(connection, query, params=()):
    connection.row_factory = sqlite3.Row
    return [dict(row) for row in connection.execute(query, params).fetchall()]


def load_database_examples(db_path=DEFAULT_DB_PATH, negative_multiplier=3, seed=7):
    if not Path(db_path).exists():
        return []

    connection = sqlite3.connect(db_path)
    random_generator = random.Random(seed)

    lost_items = rows_to_items(connection, "SELECT * FROM items WHERE item_type = 'lost'")
    found_items = rows_to_items(connection, "SELECT * FROM items WHERE item_type = 'found'")
    matched_lost_items = rows_to_items(
        connection,
        """
        SELECT * FROM items
        WHERE item_type = 'lost' AND status = 'matched' AND matched_item_id IS NOT NULL
        """,
    )

    found_by_id = {item["id"]: item for item in found_items}
    examples = []
    positive_pairs = set()

    for lost_item in matched_lost_items:
        found_item = found_by_id.get(lost_item["matched_item_id"])
        if not found_item:
            continue
        pair_key = tuple(sorted((lost_item["id"], found_item["id"])))
        positive_pairs.add(pair_key)
        examples.append({"label": 1, "lost": lost_item, "found": found_item, "source": "database"})

        candidate_negatives = [
            candidate
            for candidate in found_items
            if candidate["id"] != found_item["id"]
        ]
        random_generator.shuffle(candidate_negatives)
        for negative_item in candidate_negatives[:negative_multiplier]:
            examples.append({"label": 0, "lost": lost_item, "found": negative_item, "source": "database"})

    if not positive_pairs:
        open_lost = [item for item in lost_items if item["status"] != "matched"]
        open_found = [item for item in found_items if item["status"] != "matched"]
        negative_candidates = [(lost_item, found_item) for lost_item in open_lost for found_item in open_found]
        random_generator.shuffle(negative_candidates)
        for lost_item, found_item in negative_candidates[: max(6, len(negative_candidates) // 3)]:
            examples.append({"label": 0, "lost": lost_item, "found": found_item, "source": "database"})

    connection.close()
    return examples


def load_training_examples(db_path=DEFAULT_DB_PATH, training_data_path=DEFAULT_TRAINING_DATA_PATH):
    return load_seed_examples(training_data_path) + load_database_examples(db_path)


def fit_match_model(training_examples):
    if len(training_examples) < 6:
        raise ValueError("Not enough labeled examples to train the match model.")

    corpus = []
    for example in training_examples:
        corpus.append(serialize_item_text(example["lost"]))
        corpus.append(serialize_item_text(example["found"]))
        corpus.append(example["lost"].get("description", ""))
        corpus.append(example["found"].get("description", ""))

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
    vectorizer.fit([text for text in corpus if normalized(text)])

    pairs = [(example["lost"], example["found"]) for example in training_examples]
    labels = np.array([int(example["label"]) for example in training_examples], dtype=int)
    features = build_feature_matrix(pairs, vectorizer)

    model = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=7,
        solver="liblinear",
    )
    model.fit(features, labels)
    return model, vectorizer, features, labels


def save_model_artifacts(model, vectorizer, model_path=DEFAULT_MODEL_PATH, vectorizer_path=DEFAULT_VECTORIZER_PATH):
    metadata = {
        "model": model,
        "feature_names": FEATURE_NAMES,
    }
    with Path(model_path).open("wb") as handle:
        pickle.dump(metadata, handle)
    with Path(vectorizer_path).open("wb") as handle:
        pickle.dump(vectorizer, handle)


def load_model_artifacts(model_path=DEFAULT_MODEL_PATH, vectorizer_path=DEFAULT_VECTORIZER_PATH):
    model_file = Path(model_path)
    vectorizer_file = Path(vectorizer_path)
    if not model_file.exists() or not vectorizer_file.exists():
        return None, None
    try:
        with model_file.open("rb") as handle:
            metadata = pickle.load(handle)
        with vectorizer_file.open("rb") as handle:
            vectorizer = pickle.load(handle)
        model = metadata["model"] if isinstance(metadata, dict) else metadata
        return model, vectorizer
    except Exception:
        return None, None


def predict_match_probability(left_item, right_item, model, vectorizer):
    features = build_feature_vector(left_item, right_item, vectorizer).reshape(1, -1)
    return float(model.predict_proba(features)[0][1])
