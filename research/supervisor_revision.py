"""Apply supervisor revisions to the complete MarketLens manuscript."""
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Pt

BASE = Path(__file__).resolve().parent
FIG = BASE / 'figures'

# Numbering continues the original five academic references.
SOURCES = [
    ('https://arxiv.org/abs/2308.01118', '10.1007/s11257-024-09406-0'),
    ('https://arxiv.org/abs/2010.11060', '10.1145/3569930'),
    ('https://arxiv.org/abs/1804.11192', '10.1561/1500000066'),
    ('https://arxiv.org/abs/1911.07698', '10.1145/3434185'),
    ('https://arxiv.org/abs/2607.26074', '10.1145/3831686'),
    ('https://ir.cwi.nl/pub/33989', '10.1145/3637066'),
    ('https://arxiv.org/abs/2005.13829', '10.1145/3397271.3401233'),
    ('https://course.ccs.neu.edu/cs3200sp18s3/ssl/readings/codd.pdf', '10.1145/362384.362685'),
    ('https://www.vldb.org/pvldb/vol9/p204-leis.pdf', '10.14778/2850583.2850594'),
    ('https://www.vldb.org/pvldb/vol18/p5531-viktor.pdf', '10.14778/3750601.3760521'),
]
NEW_REFERENCES = [
    '6. Daniil, S. Reproducing Popularity Bias in Recommendation: The Effect of Evaluation Strategies / S. Daniil, M. Cuper, C. C. S. Liem, J. R. van Ossenbruggen, L. Hollink // ACM Transactions on Recommender Systems. – 2024. – Vol. 2, no. 1. – Article 5. – P. 5:1–5:39. – DOI: 10.1145/3637066.',
    '7. Ji, Y. A Re-visit of the Popularity Baseline in Recommender Systems / Y. Ji, A. Sun, J. Zhang, C. Li. // Proceedings of the 43rd International ACM SIGIR Conference. – 2020. – P. 1749–1752. – DOI: 10.1145/3397271.3401233.',
    '8. Codd, E. F. A Relational Model of Data for Large Shared Data Banks // Communications of the ACM. – 1970. – Vol. 13, no. 6. – P. 377–387. – DOI: 10.1145/362384.362685.',
    '9. Leis, V. How Good Are Query Optimizers, Really? / V. Leis, A. Gubichev, A. Mirchev, P. Boncz, A. Kemper, T. Neumann // Proceedings of the VLDB Endowment. – 2015. – Vol. 9, no. 3. – P. 204–215. – DOI: 10.14778/2850583.2850594.',
    '10. Leis, V. Still Asking: How Good Are Query Optimizers, Really? / V. Leis, A. Gubichev, A. Mirchev, P. Boncz, A. Kemper, T. Neumann // Proceedings of the VLDB Endowment. – 2025. – Vol. 18, no. 12. – P. 5531–5536. – DOI: 10.14778/3750601.3760521.',
]


def replace(paragraph, text):
    """Edit ordinary text while retaining paragraph and first run formatting."""
    runs = paragraph.runs
    if runs:
        runs[0].text = text
        for run in runs[1:]:
            run.text = ''
    else:
        paragraph.add_run(text)
    return paragraph


def find(doc, prefix):
    matches = [p for p in doc.paragraphs if p.style.name != 'TOC Entry' and p.text.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f'Expected one paragraph for {prefix!r}, found {len(matches)}')
    return matches[0]


def hyperlink(paragraph, label, url):
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement('w:r')
    props = OxmlElement('w:rPr')
    underline = OxmlElement('w:u')
    underline.set(qn('w:val'), 'single')
    props.append(underline)
    run.append(props)
    text = OxmlElement('w:t')
    text.text = label
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def append_figure(doc, before, image, caption, width):
    picture = before.insert_paragraph_before() if before else doc.add_paragraph()
    picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture.paragraph_format.first_line_indent = Cm(0)
    picture.paragraph_format.line_spacing = 1
    picture.paragraph_format.space_before = Pt(6)
    picture.paragraph_format.keep_with_next = True
    image_object = picture.add_run().add_picture(str(FIG / image), width=Cm(width))
    image_object._inline.docPr.set('descr', caption)
    label = before.insert_paragraph_before(caption) if before else doc.add_paragraph(caption)
    label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label.paragraph_format.first_line_indent = Cm(0)
    label.paragraph_format.line_spacing = 1
    label.paragraph_format.space_before = Pt(5)
    label.paragraph_format.space_after = Pt(8)
    label.paragraph_format.keep_together = True


def revise(path):
    doc = Document(path)
    cover = find(doc, 'Выполнил: студент')
    replace(cover, 'Выполнил студент группы ПрИнж25-1\nШкель Антон Алексеевич   ______________ (подпись)\n\nНаучный руководитель\nКандидат химических наук, доцент\nМихайлов Сергей Александрович   ______________ (подпись)\n______________ (дата)')
    for number in (2, 3):
        find(doc, f'Выводы по главе {number}').style = 'Heading 2'

    replacements = {
        'Обобщение публикаций приводит': 'Из этих работ следуют четыре требования к MarketLens. Популярность служит базовой стратегией, у каждой персональной рекомендации сохраняется основание, история ограничивается моментом прогноза, а точность рассматривается вместе с охватом. Эксперименты Даниил и соавторов показали, что на выводы о смещении в сторону популярных объектов влияет способ оценки [6, с. 5:1–5:3]. Поэтому в этой работе правила отбора пользователей и товаров зафиксированы до сравнения стратегий.',
        'На логическом уровне каждой сущности': 'При переходе к логической модели сущности сопоставлены с отношениями, а связи представлены ключами. Такое разделение развивает идею Э. Ф. Кодда о представлении данных через отношения и независимости логической структуры от физического хранения [8, с. 377–379]. В таблице 1 приведено торговое ядро, а в таблице 2 – события и рекомендации. PK обозначает первичный ключ, FK – внешний. Полный перечень связей приведён в приложении А.',
        'Нормализация устраняет повторение': 'На примере корзины видно, зачем понадобилось отдельное отношение CartItem. Если записывать несколько товаров в одну ячейку, к каждому из них нельзя независимо применить проверку ссылки на предложение и ограничения количества. Первая нормальная форма соблюдается за счёт отдельной строки для каждого предложения. Для второй важна зависимость количества от всей пары (cart_id, offer_id), то есть от составного ключа целиком.',
        'Популярность товара определяется': 'Популярность определяется по числу подтверждённых заказов с товаром до момента прогноза. Ji и соавторы показали на MovieLens, что результат базового метода меняется, если популярность считать на доступной к прогнозу истории [7, с. 1749–1751]. Здесь оба метода используют одинаковую временную границу. Стратегия совместных покупок считает пары разных товаров в одном заказе. Число совместных заказов делится на квадратный корень из произведения частот товаров. Для посетителя сходства суммируются по товарам его истории, уже купленные товары исключаются, а при равенстве баллов первым идёт меньший идентификатор. Если истории или кандидатов недостаточно, список дополняется популярными товарами без повторов.',
        'План до изменения содержит': 'План изменился с SCAN event на SEARCH event USING COVERING INDEX. В первом случае SQLite просматривает строки, во втором ищет по индексу и получает нужные значения из него. Leis и соавторы показывают на многоступенчатых запросах, что выбор плана зависит от данных [9, с. 204–206]. В их ретроспективе подчёркивается зависимость выводов от тестового набора [10, с. 5531–5533]. Поэтому на рисунке 2 показаны медианы только для выбранного COUNT(*). Проверка 31 повтором характеризует один запрос в локальной среде. Протокол сохранён в data/results.json.',
        'Дашборд реализован внутри вкладки': 'Вкладка «Лаборатория» показывает результаты Retailrocket и контрольного магазина. В фиксированном тесте отдельно указаны 50 000 посетителей когорты и 31 участник оценки. На рисунке 3 показан срез контрольного магазина за 1–30 октября по категории «Аудио». Из 2 383 пар с просмотром 1 860 дошли до корзины, а 1 305 – до покупки. Доля полной последовательности равна 54,76%. Так можно вручную сверить расчёт фильтра по данным на экране.',
        'Нижние блоки относятся к контрольному': 'Чтобы проверить связь каталога с событиями, в браузере открыт рекомендованный товар «Мышь Core» и добавлен в корзину. Его карточка объясняет выбор совместными покупками с «Клавиатурой Core». На рисунке 4 видны переход из рекомендации, просмотр и добавление товара. У записей один идентификатор сессии, а список отсортирован от последнего действия к первому. Карточка с раскрытым объяснением приведена в приложении Д.',
        'Исследовательские метрики Retailrocket представлены': 'Для отдельного аналитического отчёта использован Streamlit. Панель контрольного магазина читает агрегаты по дням и категориям из экспорта SQLite. Фильтры пересчитывают просмотры, корзину, покупки и долю повторных покупателей. Для последних учитываются различные подтверждённые заказы, а период воронки определяется датой просмотра. Вкладка Retailrocket отображает сохранённые результаты офлайн-оценки. Снимки обеих частей проекта и команда запуска дашборда приведены в приложении Д.',
        'Код и результаты организованы': 'Генератор, импорт Retailrocket и автоматические проверки запускаются отдельно. Репозиторий содержит инструкции, зафиксированные результаты и контрольную сумму внешнего архива. Лицензия Retailrocket указана отдельно от лицензии приложения.',
        'Для развёртывания подготовлены': 'Для внешней установки подготовлены контейнерная конфигурация и инструкция по резервированию базы. Перед запуском нужны домен, HTTPS и ограничения запросов. Публичная витрина демонстрирует операции с локальным состоянием браузера, локальная серверная версия сохраняет заказы в SQLite.',
        'Полученный результат соответствует прикладной цели': 'В реальном тесте у каждого метода получено одно попадание на 310 рекомендованных позиций. Одинаковая точность на этом срезе ограничивает выводы о качестве методов. Следующий эксперимент может проверить, помогает ли история просмотров и добавлений в корзину посетителям, у которых к моменту прогноза ещё нет покупок.',
    }
    for prefix, text in replacements.items():
        replace(find(doc, prefix), text)

    table_4_caption = find(doc, 'Таблица 4')
    append_figure(doc, table_4_caption, 'index-benchmark.png', 'Рисунок 2 – Медианное время запроса до и после добавления индекса', 15.4)
    append_figure(doc, find(doc, 'Чтобы проверить связь каталога'), 'lab.png', 'Рисунок 3 – Фильтры контрольной аналитики MarketLens', 16.7)
    append_figure(doc, find(doc, 'Для отдельного аналитического отчёта'), 'session.png', 'Рисунок 4 – Действия посетителя в одной сессии', 16.7)

    data_label = find(doc, 'Источник экспериментальных данных')
    for index, (url, query) in enumerate(SOURCES, 1):
        if index <= 5:
            # Search only after the bibliography heading, because tasks also start with digits.
            entries = doc.paragraphs
            start = next(i for i, p in enumerate(entries) if p.text == 'СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ')
            entry = next(p for p in entries[start+1:] if p.text.startswith(f'{index}. '))
            replace(entry, re.split(r'\s+–\s+URL:', entry.text, maxsplit=1)[0].rstrip('.') + '.')
        else:
            entry = data_label.insert_paragraph_before(NEW_REFERENCES[index - 6])
        entry.paragraph_format.first_line_indent = Cm(0)
        entry.paragraph_format.keep_together = True
        entry.paragraph_format.line_spacing = 1
        entry.paragraph_format.space_after = Pt(5)
        entry.add_run(' ')
        hyperlink(entry, 'Открытый текст', url)
        entry.add_run(' · ')
        hyperlink(entry, 'Google Scholar', 'https://scholar.google.com/scholar?' + urlencode({'q': query}))
        entry.add_run(' (дата обращения к тексту: 04.12.2026).')
    data_source = find(doc, 'Retailrocket. Retailrocket recommender')
    url_match = re.search(r'https://\S+', data_source.text)
    before, after = data_source.text.split(url_match.group(), 1)
    replace(data_source, before)
    hyperlink(data_source, url_match.group(), url_match.group())
    data_source.add_run(after)
    heading = doc.add_paragraph('ПРИЛОЖЕНИЕ Д', style='Heading 1')
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.first_line_indent = Cm(0)
    title = doc.add_paragraph('Витрина MarketLens и аналитическая панель')
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.first_line_indent = Cm(0)
    title.paragraph_format.keep_with_next = True
    title.runs[0].bold = True
    p = doc.add_paragraph('На рисунке Д.1 показана ')
    hyperlink(p, 'публичная витрина MarketLens', 'https://antonshkelll.github.io/marketlens-coursework/')
    p.add_run('. Рисунок Д.2 показывает карточку с раскрытым объяснением.')
    append_figure(doc, None, 'storefront.png', 'Рисунок Д.1 – Главный экран витрины MarketLens', 16.7)
    append_figure(doc, None, 'recommendation.png', 'Рисунок Д.2 – Объяснение рекомендации в каталоге', 6.0)
    p = doc.add_paragraph('На рисунке Д.3 показан дашборд Streamlit для категории «Аудио». Для запуска установить зависимости из requirements-dashboard.txt и выполнить команду python -m streamlit run dashboard.py из корня проекта. ')
    p.paragraph_format.page_break_before = True
    hyperlink(p, 'Исходный код и инструкция', 'https://github.com/antonshkelll/marketlens-coursework')
    p.add_run('.')
    append_figure(doc, None, 'streamlit.png', 'Рисунок Д.3 – Срез контрольного магазина в Streamlit', 16.7)
    doc.core_properties.comments = 'Антон Шкель КР'
    doc.save(path)
