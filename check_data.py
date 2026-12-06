"""Validate the corpus and experiment inputs without rebuilding indices."""
from collections import Counter
from urllib.parse import urlparse

from common import corpus, load, queries, tokens

TOPICS = {
    "water": "Вода",
    "forest": "Леса",
    "waste": "Отходы",
    "air": "Атмосферный воздух",
}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    docs = corpus()
    counts = Counter(doc["topic"] for doc in docs)
    require(set(counts) == set(TOPICS) and len(docs) >= 200,
            "Требуются четыре темы и не менее 200 документов.")
    require(all(doc["language"] == "ru" and doc["title"].strip() and doc["text"].strip()
                and urlparse(doc["source"]).scheme == "https" for doc in docs),
            "Проверьте язык, заголовки, аннотации и ссылки.")
    require(len({doc["source"] for doc in docs}) == len(docs),
            "Найдены повторяющиеся ссылки на публикации.")
    requests = queries()
    require(all(type(value) is int and value in (0, 1, 2)
                for row in requests for value in row["relevance"].values()),
            "Оценки релевантности должны быть 0, 1 или 2.")
    ids = {doc["doc_id"] for doc in docs}
    phrases = load("keyphrases.json")
    require(len(phrases) == 10 and set(phrases) <= ids
            and all(5 <= len(values) <= 10 and all(1 <= len(tokens(p)) <= 3 for p in values)
                    for values in phrases.values()), "Проверьте эталон ключевых фраз.")
    pairs = load("pairs.json")
    splits = {name: {doc_id for row in pairs if row["split"] == name for doc_id in row["ids"]}
              for name in ("dev", "test")}
    require(len(pairs) >= 60 and set(row["split"] for row in pairs) == set(splits)
            and all(row["reviewed"] and type(row["duplicate"]) is bool for row in pairs)
            and splits["dev"] | splits["test"] <= ids
            and not splits["dev"] & splits["test"], "Проверьте пары и разбиение без утечки.")
    for topic, name in TOPICS.items():
        print(f"{name}: {counts[topic]}")
    print(f"Всего: {len(docs)}. Запросы: {len(requests)}. Пары: {len(pairs)}. "
          f"Документы с эталонными фразами: {len(phrases)}.")
    print("Проверка структуры данных пройдена.")


if __name__ == "__main__":
    main()
