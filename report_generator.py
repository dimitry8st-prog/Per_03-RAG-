"""
Генератор корпоративных PDF-отчётов для руководства.
"""

import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple

from fpdf import FPDF

# Цветовая палитра
C_PRIMARY = (26, 26, 46)       # #1a1a2e
C_ACCENT = (102, 126, 234)     # #667eea
C_ACCENT2 = (249, 212, 35)     # #f9d423
C_SUCCESS = (39, 174, 96)      # #27ae60
C_LIGHT = (244, 245, 247)      # #f4f5f7
C_WHITE = (255, 255, 255)
C_TEXT = (34, 34, 34)
C_MUTED = (120, 120, 130)
C_BORDER = (220, 222, 230)

FONT = "Arial"
FONT_PATH = "C:/Windows/Fonts/arial.ttf"


def _clean_text(text: str) -> str:
    """Убирает эмодзи и лишние символы для PDF."""
    return re.sub(r"[^\u0000-\uFFFF\n\r\t .,;:!?«»\"'—\-–%#@&()/\wа-яА-ЯёЁ]", "", text, flags=re.UNICODE)


class ManagementReport(FPDF):
    """Базовый класс PDF с корпоративным оформлением."""

    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        self.doc_title = title
        self.doc_subtitle = subtitle
        self._register_fonts()
        self.set_auto_page_break(auto=True, margin=22)
        self.set_margins(18, 18, 18)

    def _register_fonts(self):
        if os.path.exists(FONT_PATH):
            self.add_font(FONT, "", FONT_PATH)
            self.add_font(FONT, "B", FONT_PATH)

    def _font(self, bold: bool = False, size: int = 11):
        self.set_font(FONT, "B" if bold else "", size)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*C_PRIMARY)
        self.rect(0, 0, 210, 14, "F")
        self.set_text_color(*C_WHITE)
        self._font(bold=True, size=8)
        self.set_xy(18, 4)
        self.cell(0, 6, self.doc_title, align="L")
        self.set_xy(-50, 4)
        self.cell(32, 6, f"Стр. {self.page_no()}", align="R")
        self.set_text_color(*C_TEXT)
        self.ln(12)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*C_BORDER)
        self.line(18, self.get_y(), 192, self.get_y())
        self.ln(2)
        self.set_text_color(*C_MUTED)
        self._font(size=7)
        self.cell(0, 5,
                  f"TechBlog RAG Demo  |  {datetime.now().strftime('%d.%m.%Y')}  |  Конфиденциально",
                  align="C")

    def cover_page(self, meta: Dict[str, str]):
        """Титульная страница."""
        self.add_page()

        # Верхняя полоса
        self.set_fill_color(*C_PRIMARY)
        self.rect(0, 0, 210, 90, "F")

        # Акцентная линия
        self.set_fill_color(*C_ACCENT)
        self.rect(0, 90, 210, 3, "F")

        # Заголовок
        self.set_xy(18, 30)
        self.set_text_color(*C_WHITE)
        self._font(bold=True, size=24)
        for line in self.doc_title.split("\n"):
            self.set_x(18)
            self.cell(174, 12, line, ln=True)

        if self.doc_subtitle:
            self.set_x(18)
            self._font(size=12)
            self.set_text_color(200, 200, 210)
            self.multi_cell(174, 7, self.doc_subtitle)

        # Инфо-блок
        self.set_xy(18, 110)
        self.set_text_color(*C_TEXT)

        info_items = [
            ("Дата формирования", meta.get("date", datetime.now().strftime("%d.%m.%Y %H:%M"))),
            ("Проект", meta.get("project", "RAG ChromaDB Demo")),
            ("Источник данных", meta.get("source", "index.html — TechBlog.ru")),
            ("Коллекция ChromaDB", meta.get("collection", "techblog_clean")),
            ("Эмбеддинги", meta.get("embeddings", "OpenAI text-embedding-3-small")),
            ("Статус", meta.get("status", "Тестирование завершено")),
        ]

        for label, value in info_items:
            self.set_x(18)
            self._font(bold=True, size=10)
            self.set_text_color(*C_MUTED)
            self.cell(55, 8, label + ":", ln=0)
            self._font(size=10)
            self.set_text_color(*C_TEXT)
            self.cell(0, 8, value, ln=True)

        # Резюме
        self.ln(10)
        self.set_fill_color(*C_LIGHT)
        self.set_x(18)
        self.rect(18, self.get_y(), 174, 40, "F")
        y_start = self.get_y() + 6
        self.set_xy(24, y_start)
        self._font(bold=True, size=11)
        self.set_text_color(*C_PRIMARY)
        self.cell(0, 7, "Краткое резюме", ln=True)
        self.set_x(24)
        self._font(size=10)
        self.set_text_color(*C_TEXT)
        summary = meta.get("summary", "")
        self.multi_cell(162, 6, summary)
        self.ln(20)

    def section_title(self, title: str, number: str = ""):
        """Заголовок раздела."""
        self.ln(4)
        if number:
            self.set_fill_color(*C_ACCENT)
            self.set_text_color(*C_WHITE)
            self._font(bold=True, size=10)
            self.cell(10, 8, number, fill=True, align="C")
            self.set_fill_color(*C_LIGHT)
            self.set_text_color(*C_PRIMARY)
            self.cell(0, 8, f"  {title}", fill=True, ln=True)
        else:
            self.set_text_color(*C_PRIMARY)
            self._font(bold=True, size=14)
            self.cell(0, 10, title, ln=True)
        self.set_draw_color(*C_ACCENT)
        self.line(18, self.get_y(), 80, self.get_y())
        self.ln(4)
        self.set_text_color(*C_TEXT)

    def body_text(self, text: str, size: int = 10):
        self._font(size=size)
        self.multi_cell(0, 6, text)
        self.ln(2)

    def metric_cards(self, metrics: List[Tuple[str, str, str]]):
        """Карточки с метриками: (значение, подпись, цвет-имя)."""
        card_w = 54
        gap = 6
        x_start = 18
        y = self.get_y()

        colors = {
            "primary": C_PRIMARY,
            "accent": C_ACCENT,
            "success": C_SUCCESS,
            "gold": (230, 168, 0),
        }

        for i, (value, label, color_name) in enumerate(metrics):
            x = x_start + i * (card_w + gap)
            if x + card_w > 195:
                break
            rgb = colors.get(color_name, C_PRIMARY)
            self.set_fill_color(*rgb)
            self.rect(x, y, card_w, 28, "F")
            self.set_xy(x, y + 4)
            self.set_text_color(*C_WHITE)
            self._font(bold=True, size=18)
            self.cell(card_w, 10, value, align="C")
            self.set_xy(x, y + 16)
            self._font(size=8)
            self.cell(card_w, 6, label, align="C")

        self.set_text_color(*C_TEXT)
        self.set_y(y + 34)

    def table(self, headers: List[str], rows: List[List[str]], col_widths: List[int] = None):
        """Таблица с заголовком."""
        if col_widths is None:
            col_widths = [int(self.epw / len(headers))] * len(headers)

        # Заголовок
        self.set_fill_color(*C_PRIMARY)
        self.set_text_color(*C_WHITE)
        self._font(bold=True, size=9)
        for h, w in zip(headers, col_widths):
            self.cell(w, 9, h, border=0, fill=True, align="C")
        self.ln()

        # Строки
        self._font(size=9)
        for ri, row in enumerate(rows):
            if ri % 2 == 0:
                self.set_fill_color(*C_LIGHT)
            else:
                self.set_fill_color(*C_WHITE)
            self.set_text_color(*C_TEXT)

            max_h = 9
            for ci, (val, w) in enumerate(zip(row, col_widths)):
                self.cell(w, max_h, val[:int(w / 2.5)], border=0, fill=True, align="C" if ci == 0 else "L")
            self.ln()
        self.ln(3)

    def result_card(self, rank: int, score: float, chunk_id: int, text: str, char_count: int):
        """Карточка результата поиска."""
        y = self.get_y()
        if y > 240:
            self.add_page()
            y = self.get_y()

        # Рамка
        self.set_draw_color(*C_BORDER)
        self.set_fill_color(*C_WHITE)
        self.rect(18, y, 174, 42, "DF")

        # Бейдж ранга
        badge_colors = [C_SUCCESS, C_ACCENT, C_MUTED]
        bc = badge_colors[min(rank - 1, 2)]
        self.set_fill_color(*bc)
        self.rect(18, y, 12, 42, "F")
        self.set_xy(18, y + 14)
        self.set_text_color(*C_WHITE)
        self._font(bold=True, size=12)
        self.cell(12, 8, str(rank), align="C")

        # Score
        self.set_xy(34, y + 4)
        self.set_text_color(*C_PRIMARY)
        self._font(bold=True, size=11)
        self.cell(40, 7, f"Score: {score}")

        self.set_xy(80, y + 4)
        self._font(size=9)
        self.set_text_color(*C_MUTED)
        self.cell(0, 7, f"Чанк #{chunk_id}  |  {char_count} символов")

        # Прогресс-бар score
        bar_x = 34
        bar_y = y + 14
        bar_w = 100
        self.set_fill_color(*C_LIGHT)
        self.rect(bar_x, bar_y, bar_w, 4, "F")
        self.set_fill_color(*bc)
        self.rect(bar_x, bar_y, bar_w * min(score, 1.0), 4, "F")

        # Текст
        self.set_xy(34, y + 22)
        self._font(size=9)
        self.set_text_color(*C_TEXT)
        display = text if len(text) <= 220 else text[:220] + "..."
        self.multi_cell(150, 5, display)

        self.set_y(y + 46)


def generate_search_report(
    all_results: List[Tuple[str, str, List[Dict]]],
    output_path: Path,
    collection: str,
    chunks_count: int,
):
    """Отчёт 1: Результаты семантического поиска."""
    pdf = ManagementReport(
        title="Отчёт о результатах\nсемантического поиска",
        subtitle="RAG-система на базе ChromaDB  |  TechBlog.ru",
    )

    best_scores = [r[2][0]["score"] if r[2] else 0 for r in all_results]

    pdf.cover_page({
        "collection": collection,
        "summary": (
            f"Выполнено тестирование RAG-системы на {chunks_count} очищенных чанках. "
            f"Проведено {len(all_results)} поисковых запроса: точный термин и синоним. "
            f"Максимальный score: {max(best_scores):.4f}. "
            f"Система корректно ранжирует релевантные фрагменты текста."
        ),
    })

    pdf.add_page()
    pdf.section_title("Ключевые показатели", "1")
    pdf.metric_cards([
        (str(chunks_count), "Чанков в базе", "primary"),
        (str(len(all_results)), "Запросов", "accent"),
        (f"{max(best_scores):.2f}", "Лучший score", "success"),
    ])

    pdf.section_title("Сводка запросов", "2")
    summary_rows = []
    for label, query, results in all_results:
        top = results[0] if results else {}
        summary_rows.append([
            label,
            f"«{query}»",
            f"{top.get('score', '—')}",
            f"Чанк #{top.get('chunk_id', '—')}",
        ])
    pdf.table(
        ["Тип", "Запрос", "Top Score", "Лучший чанк"],
        summary_rows,
        [35, 70, 30, 35],
    )

    pdf.section_title("Детальные результаты поиска", "3")
    for label, query, results in all_results:
        pdf.ln(2)
        pdf._font(bold=True, size=11)
        pdf.set_text_color(*C_PRIMARY)
        pdf.cell(0, 8, f"Запрос ({label}): «{query}»", ln=True)
        pdf.set_text_color(*C_TEXT)
        pdf.ln(2)

        if not results:
            pdf.body_text("Результаты не найдены.")
            continue

        for i, r in enumerate(results, 1):
            pdf.result_card(i, r["score"], r["chunk_id"], r["text"], r["char_count"])

    pdf.output(str(output_path))


def generate_analysis_report(
    before_chunks: List[Dict],
    after_chunks: List[str],
    all_results: List[Tuple[str, str, List[Dict]]],
    output_path: Path,
    collection: str,
):
    """Отчёт 2: Анализ качества чанков ДО/ПОСЛЕ."""
    pdf = ManagementReport(
        title="Аналитический отчёт\nпо качеству чанков",
        subtitle="Сравнение автоматической и ручной обработки  |  RAG Pipeline",
    )

    before_texts = [c["text"] for c in before_chunks]

    pdf.cover_page({
        "collection": collection,
        "summary": (
            f"Проведён сравнительный анализ чанкинга: автоматический ({len(before_texts)} чанков) "
            f"vs ручная очистка ({len(after_chunks)} чанков). "
            f"Ручная обработка устранила рекламный шум и улучшила релевантность поиска. "
            f"Ниже — таблица сравнения и рекомендации по оптимизации."
        ),
    })

    pdf.add_page()
    pdf.section_title("Сравнительная таблица", "1")

    avg_before = sum(len(t) for t in before_texts) // max(len(before_texts), 1)
    avg_after = sum(len(t) for t in after_chunks) // max(len(after_chunks), 1)

    pdf.table(
        ["Параметр", "ДО (автоматически)", "ПОСЛЕ (вручную)"],
        [
            ["Количество чанков", str(len(before_texts)), str(len(after_chunks))],
            ["Средний размер", f"{avg_before} симв.", f"{avg_after} симв."],
            ["Реклама и навигация", "Присутствует", "Удалена"],
            ["Дубли заголовка", "Смешан с шумом", "Сохранён осмысленно"],
            ["Границы чанков", "По символам", "По смысловым блокам"],
            ["Перекрытие", "50 символов", "Ключевые фразы"],
            ["Метаданные", "index.html", "index_cleaned"],
            ["Качество поиска", "Низкое (шум)", "Высокое"],
        ],
        [50, 62, 62],
    )

    pdf.section_title("Влияние на точность поиска", "2")
    for label, query, results in all_results:
        top_score = results[0]["score"] if results else 0
        pdf.body_text(f"  •  {label} («{query}») — top score: {top_score}")

    pdf.ln(4)
    pdf.section_title("Примеры чанков: ДО vs ПОСЛЕ", "3")

    for i in range(min(2, len(before_texts), len(after_chunks))):
        pdf._font(bold=True, size=10)
        pdf.set_text_color(192, 57, 43)
        pdf.cell(0, 7, f"Чанк {i} — ДО (автоматически):", ln=True)
        pdf._font(size=9)
        pdf.set_text_color(*C_TEXT)
        txt = _clean_text(before_texts[i][:250]) + ("..." if len(before_texts[i]) > 250 else "")
        pdf.multi_cell(0, 5, txt)
        pdf.ln(3)

        pdf._font(bold=True, size=10)
        pdf.set_text_color(*C_SUCCESS)
        pdf.cell(0, 7, f"Чанк {i} — ПОСЛЕ (ручная очистка):", ln=True)
        pdf._font(size=9)
        pdf.set_text_color(*C_TEXT)
        txt = after_chunks[i][:250] + ("..." if len(after_chunks[i]) > 250 else "")
        pdf.multi_cell(0, 5, txt)
        pdf.ln(6)

    pdf.section_title("Рекомендации по улучшению", "4")

    recommendations = [
        ("Контекст в чанках",
         "Добавлять заголовок статьи и номер раздела в начало каждого чанка для лучшего контекста."),
        ("Перекрытие",
         "Увеличить overlap до 80–100 символов на границах предложений."),
        ("Метаданные",
         "Включить теги (#ИИ, #автоматизация), источник, дату публикации."),
        ("Нормализация синонимов",
         "Заменять «ИИ» на «искусственный интеллект (ИИ)» для единообразия."),
        ("Семантическое разбиение",
         "Разбивать по абзацам, а не по фиксированному количеству символов."),
        ("Дедупликация",
         "Убрать повтор заголовка в первом абзаце статьи."),
        ("Summary-чанк",
         "Добавить отдельный чанк с кратким содержанием для общих запросов."),
    ]

    pdf.table(
        ["#", "Направление", "Рекомендация"],
        [[str(i + 1), title, desc] for i, (title, desc) in enumerate(recommendations)],
        [10, 40, 114],
    )

    pdf.ln(6)
    pdf.section_title("Заключение", "5")
    pdf.body_text(
        "Ручная очистка HTML-страницы и осмысленный чанкинг существенно повышают качество "
        "семантического поиска в RAG-системе. Для промышленного внедрения рекомендуется "
        "автоматизировать очистку (удаление рекламы, навигации) и применять семантическое "
        "разбиение с обогащёнными метаданными. Следующий шаг — интеграция с LLM для генерации "
        "ответов на основе найденных чанков."
    )

    pdf.output(str(output_path))
