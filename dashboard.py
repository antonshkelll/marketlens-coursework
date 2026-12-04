"""Interactive BI report backed by the reproducible MarketLens exports."""
from datetime import date
import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='MarketLens | Аналитика маркетплейса', layout='wide')

@st.cache_data
def load_exports():
    with (ROOT / 'docs/data.json').open(encoding='utf-8') as file:
        return json.load(file)


def percent(numerator, denominator):
    return f'{numerator / denominator:.2%}'.replace('.', ',') if denominator else '—'


def control_panel(data):
    frame = pd.DataFrame(data['analytics'], columns=['Дата', 'Категория', 'Просмотры', 'Корзина', 'Покупки'])
    dates = frame['Дата'].sort_values()
    first, last = map(date.fromisoformat, (dates.iloc[0], dates.iloc[-1]))
    left, right = st.columns(2)
    selected = left.date_input('Период просмотров', value=(first, last), min_value=first, max_value=last)
    categories = ['Все категории', *data['categories']]
    category = right.selectbox('Категория', categories)
    if len(selected) != 2:
        st.info('Выберите дату окончания периода.')
        return
    start, end = (d.isoformat() for d in selected)
    filtered = frame[frame['Дата'].between(start, end)]
    category_id = categories.index(category)
    if category_id:
        filtered = filtered[filtered['Категория'] == category_id]
    views, carts, orders = (int(filtered[column].sum()) for column in ('Просмотры', 'Корзина', 'Покупки'))
    distinct_orders = {}
    for day, group, buyer, order in data['order_activity']:
        if start <= day <= end and (not category_id or group == category_id):
            distinct_orders.setdefault(buyer, set()).add(order)
    repeat_buyers = sum(len(orders) > 1 for orders in distinct_orders.values())
    columns = st.columns(5)
    for column, label, value in zip(columns, ('Просмотры', 'Корзина', 'Покупки', 'Конверсия', 'Повторные покупатели'),
                                    (views, carts, orders, percent(orders, views), percent(repeat_buyers, len(distinct_orders)))):
        column.metric(label, value if isinstance(value, str) else f'{value:,}'.replace(',', ' '))
    st.caption('Воронка считает пары «сессия – товар» по дате просмотра. Повторный покупатель имеет два или более подтверждённых заказа в срезе.')
    st.line_chart(filtered.groupby('Дата', as_index=False)[['Просмотры', 'Корзина', 'Покупки']].sum(), x='Дата')


def recommendations_panel(data):
    result = data['real_results']
    st.caption('Retailrocket, фиксированный тестовый период. Фильтры контрольного магазина на таблицу не влияют.')
    columns = st.columns(3)
    columns[0].metric('Посетители когорты', f"{result['users']:,}".replace(',', ' '))
    columns[1].metric('События', f"{result['events']:,}".replace(',', ' '))
    columns[2].metric('Участники оценки точности', result['test']['popularity']['eligible_users'])
    results = []
    for key, label in [('popularity', 'Популярность'), ('cooccurrence', 'Совместные покупки')]:
        metrics = result['test'][key]
        results.append({'Стратегия': label, 'Precision@10': f"{metrics['precision_at_10']:.6f}",
                        'Recall@10': f"{metrics['recall_at_10']:.6f}", 'Охват': f"{metrics['coverage']:.5%}"})
    st.dataframe(pd.DataFrame(results), hide_index=True)
    st.link_button('Источник данных Retailrocket', result['source_url'])


data = load_exports()
st.title('MarketLens | Аналитика маркетплейса')
st.caption('Воспроизводимый отчёт по данным курсового проекта')
control_tab, real_tab = st.tabs(['Контрольный магазин', 'Рекомендации Retailrocket'])
with control_tab:
    control_panel(data)
with real_tab:
    recommendations_panel(data)
