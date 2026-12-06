"""Collect and review OpenAlex records before publishing data/corpus.json."""
import argparse
import csv
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TOPICS = {
    "water": ("очистка сточных вод", "качество поверхностных вод",
              "загрязнение водоёмов", "подземные воды",
              "питьевая вода", "гидрохимический мониторинг",
              "тяжёлые металлы в воде", "водные ресурсы"),
    "forest": ("лесные пожары", "лесные экосистемы", "лесовосстановление",
               "состояние лесных насаждений", "лесные ресурсы",
               "биоразнообразие лесов", "восстановление лесов", "рубки леса"),
    "waste": ("переработка отходов", "твёрдые коммунальные отходы",
              "утилизация отходов", "захоронение отходов",
              "раздельный сбор отходов", "промышленные отходы",
              "отходы пластика", "золошлаковые отходы"),
    "air": ("загрязнение атмосферного воздуха", "качество атмосферного воздуха",
            "выбросы автотранспорта", "мониторинг атмосферы",
            "мелкодисперсные частицы в воздухе", "промышленные выбросы в атмосферу",
            "загрязнение воздушного бассейна", "оксиды азота в атмосферном воздухе"),
}
PATTERNS = {
    "water": r"\b(?:вод\w*|рек[аиуое]\w*|водо[её]м\w*|гидрохими\w*|водоснабж\w*|сточн\w*)\b",
    "forest": r"\b(?:лес\w*|древосто\w*|лесовосстанов\w*|выруб\w*)\b",
    "waste": r"\b(?:отход\w*|рециклинг\w*|вторсыр\w*|мусор\w*|золошлак\w*)\b",
    "air": r"\b(?:атмосфер\w*|воздух\w*|воздушн\w+ бассейн\w*|смог\w*)\b",
}
DATA = Path(__file__).resolve().parent / "data"
POOL = DATA / "openalex_candidates.json"
REVIEW = DATA / "openalex_review.csv"
CORPUS = DATA / "corpus.json"


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def russian(text):
    letters = [letter for letter in text.lower() if letter.isalpha()]
    return bool(letters) and sum("а" <= letter <= "я" or letter == "ё"
                                 for letter in letters) / len(letters) >= 0.8


def record(work, topic, phrase):
    index = work.get("abstract_inverted_index") or {}
    title = work.get("title") or ""
    words = {position: token for token, positions in index.items() for position in positions}
    abstract = " ".join(words[position] for position in sorted(words))
    if (work.get("language") != "ru" or len(words) < 25
            or not russian(title) or not russian(abstract)
            or not re.search(PATTERNS[topic], title, re.I)):
        return None
    location = work.get("primary_location") or {}
    journal = location.get("source") or {}
    if journal.get("type") != "journal":
        return None
    return dict(topic=topic, language="ru", title=title, text=abstract,
                year=work.get("publication_year"), journal=journal.get("display_name"),
                doi=work.get("doi"), source=work.get("doi") or work["id"],
                openalex_id=work["id"], search_phrase=phrase)


def identity(doc):
    title = re.sub(r"[^\w]+", "", doc["title"].casefold().replace("ё", "е"))
    abstract = " ".join(doc["text"].casefold().split())
    return {value for value in (doc["openalex_id"], doc.get("doi"), title, abstract) if value}


def marks():
    if not REVIEW.exists():
        return {}
    with REVIEW.open(encoding="utf-8-sig", newline="") as stream:
        return {row["openalex_id"]: row["decision"].strip().lower()
                for row in csv.DictReader(stream, delimiter=";")}


def collect(target, pages):
    docs = json.loads(POOL.read_text(encoding="utf-8")) if POOL.exists() else []
    decisions = marks()
    seen = set().union(*(identity(doc) for doc in docs))
    counts = Counter(doc["topic"] for doc in docs
                     if decisions.get(doc["openalex_id"]) != "no")
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(
        total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504],
        respect_retry_after_header=False)))
    params = {"filter": "language:ru,type:article,has_abstract:true",
              "select": "id,doi,title,language,abstract_inverted_index,publication_year,primary_location",
              "per_page": 100}
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    failure = None
    for topic, phrases in TOPICS.items():
        for page in range(1, pages + 1):
            for phrase in phrases:
                if counts[topic] >= target or failure:
                    break
                try:
                    response = session.get("https://api.openalex.org/works",
                                           params=dict(params, search=phrase, page=page),
                                           timeout=30)
                    if not response.ok:
                        failure = f"OpenAlex HTTP {response.status_code}"
                        break
                    results = response.json()["results"]
                except (requests.RequestException, ValueError, KeyError) as error:
                    failure = f"OpenAlex: {type(error).__name__}"
                    break
                for work in results:
                    doc = record(work, topic, phrase)
                    if doc is None or identity(doc) & seen:
                        continue
                    seen.update(identity(doc))
                    docs.append(doc)
                    counts[topic] += 1
                    if counts[topic] >= target:
                        break
                print(f"{topic}: {counts[topic]}/{target} | {phrase} | стр. {page}", flush=True)
            if counts[topic] >= target or failure:
                break
        if failure:
            break
    write_json(POOL, docs)
    columns = ("decision", "topic", "title", "text", "year", "journal", "source", "openalex_id")
    temporary = REVIEW.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, columns, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        for doc in docs:
            writer.writerow(dict(doc, decision=decisions.get(doc["openalex_id"], "")))
    temporary.replace(REVIEW)
    print("Кандидаты без отклонённых:", {topic: counts[topic] for topic in TOPICS})
    print(REVIEW)
    if failure:
        raise SystemExit(f"{failure}. Кандидаты сохранены. При 401/403/429 проверьте ключ и лимит API.")


def publish(allow_200):
    decisions = marks()
    if set(decisions.values()) - {"", "yes", "no"}:
        raise SystemExit("В столбце decision допустимы yes, no и пустое значение.")
    docs = json.loads(POOL.read_text(encoding="utf-8"))
    counts = Counter()
    selected = []
    for doc in docs:
        topic = doc["topic"]
        if decisions.get(doc["openalex_id"]) == "yes" and counts[topic] < 60:
            counts[topic] += 1
            selected.append(dict(doc, doc_id=f"D{len(selected) + 1:04}"))
    print("Одобрено для корпуса:", {topic: counts[topic] for topic in TOPICS},
          f"| Всего: {len(selected)}")
    if len(selected) != 240 and not (
            allow_200 and len(selected) >= 200 and all(counts[topic] for topic in TOPICS)):
        raise SystemExit("Недостаточно одобренных записей. data/corpus.json не изменён.")
    if CORPUS.exists() and json.loads(CORPUS.read_text(encoding="utf-8")) == selected:
        print("Корпус уже записан:", CORPUS)
        return
    if any((DATA / name).exists() for name in ("queries.json", "keyphrases.json", "pairs.json")):
        raise SystemExit("Обнаружена разметка прежнего корпуса. Сохраните её отдельно перед заменой.")
    if CORPUS.exists():
        backup = DATA / "corpus_before_openalex.json"
        if not backup.exists():
            shutil.copy2(CORPUS, backup)
    write_json(CORPUS, selected)
    print("Корпус записан:", CORPUS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("collect")
    scan.add_argument("--per-topic", type=int, default=80)
    scan.add_argument("--pages", type=int, choices=range(1, 11), default=3)
    finalize = commands.add_parser("publish")
    finalize.add_argument("--allow-200", action="store_true")
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    if args.command == "collect":
        if args.per_topic < 1:
            parser.error("--per-topic must be positive")
        collect(args.per_topic, args.pages)
    else:
        publish(args.allow_200)


if __name__ == "__main__":
    main()
