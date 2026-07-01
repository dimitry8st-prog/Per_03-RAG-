"""
Тест RAG-системы: ручная очистка index.html, чанкинг, загрузка в ChromaDB, поиск, PDF-отчёты.

Использование:
    python test_rag_system.py
    python test_rag_system.py --no-openai
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple

from dotenv import load_dotenv

from loader.html_loader import load_html
from loader.chunker import create_chunks_with_metadata
from chroma.chroma_client import ChromaDBClient
from report_generator import generate_search_report, generate_analysis_report

# --- Ручная очистка: только содержимое статьи, без навигации и рекламы ---

MANUAL_CLEANED_CHUNKS = [
    (
        "Искусственный интеллект меняет рынок труда быстрее, чем мы успеваем переучиться. "
        "Искусственный интеллект меняет рынок труда быстрее, чем большинство специалистов "
        "успевают переучиться. По данным McKinsey, к 2030 году около 30% рабочих задач "
        "будут автоматизированы. Это касается не только рутинных операций, но и аналитики, "
        "юриспруденции и медицины."
    ),
    (
        "По данным McKinsey: «К 2030 году около 30% рабочих задач будут автоматизированы». "
        "Эксперты утверждают, что в ближайшие 5 лет наиболее востребованными станут "
        "специалисты, умеющие работать в связке с ИИ-инструментами. Те, кто игнорирует "
        "эти изменения, рискуют оказаться за бортом рынка. Автоматизация затрагивает "
        "аналитику, юриспруденцию и медицину — не только рутинные операции."
    ),
    (
        "Что делать уже сегодня? Осваивать новые навыки, следить за трендами и не бояться "
        "экспериментировать. Будущее принадлежит тем, кто умеет адаптироваться. "
        "Специалистам рекомендуется освоить работу с ИИ-инструментами и отслеживать "
        "изменения на рынке труда. Темы статьи: искусственный интеллект, автоматизация, "
        "будущее профессий, рынок труда."
    ),
]

TEST_QUESTIONS = [
    {"label": "Точный термин", "query": "McKinsey"},
    {"label": "Синоним", "query": "автоматизация рабочих задач"},
]

COLLECTION_NAME = "techblog_clean"
OUTPUT_DIR = Path(__file__).parent / "output"


def validate_chunks(chunks: List[str], min_size: int = 300, max_size: int = 500) -> None:
    for i, chunk in enumerate(chunks):
        length = len(chunk)
        if length < min_size or length > max_size:
            print(f"  ⚠ Чанк {i}: {length} символов (целевой диапазон {min_size}–{max_size})")
        else:
            print(f"  ✓ Чанк {i}: {length} символов")


def get_before_chunks(html_path: str) -> List[Dict]:
    """Автоматическое извлечение без ручной очистки (для сравнения)."""
    text = load_html(html_path)
    return create_chunks_with_metadata(
        text=text,
        chunk_size=400,
        overlap=50,
        source="index.html",
        doc_type="html",
    )


def ingest_manual_chunks(
    chunks: List[str],
    use_openai: bool,
    openai_api_key: str | None,
) -> ChromaDBClient:
    client = ChromaDBClient(
        persist_directory="./chroma_db",
        collection_name=COLLECTION_NAME,
    )

    try:
        client.delete_collection()
    except Exception:
        pass

    client.get_or_create_collection()

    metadatas = []
    ids = []
    for i, chunk in enumerate(chunks):
        metadatas.append({
            "source": "index_cleaned",
            "type": "manual",
            "chunk_id": i,
            "total_chunks": len(chunks),
            "char_count": len(chunk),
        })
        ids.append(f"techblog_clean_{i}")

    if use_openai:
        client.add_documents_with_openai_embeddings(
            texts=chunks,
            metadatas=metadatas,
            ids=ids,
            openai_api_key=openai_api_key,
        )
    else:
        client.add_documents(texts=chunks, metadatas=metadatas, ids=ids)

    return client


def run_search(
    client: ChromaDBClient,
    query: str,
    n_results: int,
    use_openai: bool,
    openai_api_key: str | None,
) -> List[Dict]:
    if use_openai:
        results = client.search_with_openai_embedding(
            query=query,
            n_results=n_results,
            openai_api_key=openai_api_key,
        )
    else:
        results = client.search(query=query, n_results=n_results)

    parsed = []
    for doc, meta, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        # ChromaDB L2: чем меньше distance, тем релевантнее
        score = round(1 / (1 + distance), 4)
        parsed.append({
            "text": doc,
            "score": score,
            "distance": round(distance, 4),
            "chunk_id": meta.get("chunk_id"),
            "char_count": meta.get("char_count"),
        })
    return parsed


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(description="Тест RAG: очистка, чанкинг, поиск, PDF")
    parser.add_argument("--no-openai", action="store_true", help="Использовать встроенные эмбеддинги ChromaDB")
    parser.add_argument("--html", default="DZ/index.html", help="Путь к index.html")
    args = parser.parse_args()

    use_openai = not args.no_openai
    openai_key = os.getenv("OPENAI_API_KEY")
    html_path = str(Path(__file__).parent / args.html)

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("=" * 70)
    print("ЭТАП 1: Ручная очистка и чанкинг")
    print("=" * 70)

    print("\nОчищенные чанки (300–500 символов):")
    validate_chunks(MANUAL_CLEANED_CHUNKS)

    for i, chunk in enumerate(MANUAL_CLEANED_CHUNKS):
        print(f"\n--- Чанк {i} ---")
        print(chunk)

    print("\n" + "=" * 70)
    print("Загрузка в ChromaDB")
    print("=" * 70)

    client = ingest_manual_chunks(MANUAL_CLEANED_CHUNKS, use_openai, openai_key)
    stats = client.get_collection_stats()
    print(f"  Документов в коллекции: {stats['document_count']}")

    print("\n" + "=" * 70)
    print("Поиск: 2 вопроса")
    print("=" * 70)

    all_results = []
    for q in TEST_QUESTIONS:
        print(f"\n🔍 {q['label']}: «{q['query']}»")
        results = run_search(client, q["query"], n_results=3, use_openai=use_openai, openai_api_key=openai_key)
        all_results.append((q["label"], q["query"], results))

        for i, r in enumerate(results, 1):
            print(f"  [{i}] Score: {r['score']} | Чанк {r['chunk_id']}")
            print(f"      {r['text'][:120]}...")

    print("\n" + "=" * 70)
    print("Генерация PDF-отчётов для руководства")
    print("=" * 70)

    search_pdf = OUTPUT_DIR / "Отчет_результаты_поиска_RAG.pdf"
    analysis_pdf = OUTPUT_DIR / "Отчет_анализ_чанков_RAG.pdf"

    before_chunks = get_before_chunks(html_path)

    generate_search_report(
        all_results, search_pdf, COLLECTION_NAME, len(MANUAL_CLEANED_CHUNKS)
    )
    print(f"  PDF сохранён: {search_pdf}")

    generate_analysis_report(
        before_chunks, MANUAL_CLEANED_CHUNKS, all_results, analysis_pdf, COLLECTION_NAME
    )
    print(f"  PDF сохранён: {analysis_pdf}")

    print("\n" + "=" * 70)
    print("ГОТОВО")
    print("=" * 70)
    print(f"  Результаты поиска: {search_pdf}")
    print(f"  Анализ чанков:     {analysis_pdf}")


if __name__ == "__main__":
    main()
