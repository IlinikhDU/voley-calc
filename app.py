import streamlit as st
import streamlit.components.v1 as components
import math
import json

st.set_page_config(page_title="Волейбол: расчёт", page_icon="🏐", layout="centered")

# --- КОМПАКТНЫЕ ОТСТУПЫ ДЛЯ ТЕЛЕФОНА ---
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1.5rem;
            max-width: 600px;
        }
        div[data-testid="stVerticalBlock"] > div {
            gap: 0.5rem;
        }
        h2 {
            padding-top: 0rem !important;
            padding-bottom: 0.2rem !important;
            font-size: 1.5rem !important;
        }
    </style>
""", unsafe_allow_html=True)

# --- 1. НАСТРОЙКИ ПО УМОЛЧАНИЮ ---
DEFAULT_PAYMENT = "Дмитрий И. | +7 (917) 312-48-73 (Т-Банк)"
saved_payment = st.query_params.get("pay", DEFAULT_PAYMENT)

st.subheader("🏐 Расчёт за волейбол")

# --- 2. ОСНОВНЫЕ ПАРАМЕТРЫ ИГРЫ В ОДИН РЯД ---
c1, c2, c3 = st.columns(3)
with c1:
    total_cost = st.number_input("Зал (₽)", min_value=100, value=3000, step=100)
with c2:
    total_hours = st.number_input("Часов", min_value=1.0, max_value=10.0, value=2.0, step=0.5)
with c3:
    total_players = st.number_input("Игроков", min_value=2, max_value=30, value=10, step=1)

# --- 3. ИГРОКИ С НЕПОЛНЫМ ВРЕМЕНЕМ ---
partial_count = st.number_input(
    "Кто играл неполное время (чел.)",
    min_value=0,
    max_value=int(total_players) - 1,
    value=0,
    step=1
)

partial_players = []
if partial_count > 0:
    for i in range(partial_count):
        p_col1, p_col2 = st.columns([2.2, 1])
        with p_col1:
            name = st.text_input(
                f"Имя #{i + 1}",
                value=f"Игрок {i + 1}",
                key=f"name_{i}",
                label_visibility="collapsed"
            )
        with p_col2:
            hrs = st.number_input(
                f"Часы #{i + 1}",
                min_value=0.5,
                max_value=float(total_hours - 0.5),
                value=min(1.0, float(total_hours - 0.5)),
                step=0.5,
                key=f"hrs_{i}",
                label_visibility="collapsed"
            )
        partial_players.append({"name": name, "hours": hrs})

# --- 4. РЕКВИЗИТЫ И КНОПКА СОХРАНЕНИЯ В ОДНУ СТРОКУ ---
pay_col1, pay_col2 = st.columns([3, 1], vertical_alignment="bottom")
with pay_col1:
    payment_info = st.text_input("Кому переводить", value=saved_payment)
with pay_col2:
    if payment_info != saved_payment:
        if st.button("💾 В ссылку", use_container_width=True, help="Сохранить реквизиты в URL"):
            st.query_params["pay"] = payment_info
            st.toast("Сохранено в ссылку! Добавьте страницу в закладки.")

# --- 5. РАСЧЁТ ---
if st.button("Рассчитать", type="primary", use_container_width=True):
    total_minutes = int(round(total_hours * 60))
    cost_per_minute = total_cost / total_minutes
    full_players_count = total_players - partial_count

    players = []
    for _ in range(full_players_count):
        players.append({"name": "Полное время", "mins": total_minutes, "cost": 0.0, "is_full": True})
    for p in partial_players:
        players.append({"name": p["name"], "mins": int(round(p["hours"] * 60)), "cost": 0.0, "is_full": False,
                        "hours": p["hours"]})

    time_points = sorted(list(set([0, total_minutes] + [p["mins"] for p in players])))

    for i in range(len(time_points) - 1):
        t_start = time_points[i]
        t_end = time_points[i + 1]
        interval_duration = t_end - t_start

        active_players = [p for p in players if p["mins"] >= t_end]

        if active_players:
            interval_cost = interval_duration * cost_per_minute
            share_per_player = interval_cost / len(active_players)
            for p in active_players:
                p["cost"] += share_per_player

    full_player_cost = math.ceil(players[0]["cost"])

    # --- 6. СООБЩЕНИЕ ---
    lines = [
        f"🏐 Расчёт за волейбол ({total_hours:g} ч, зал {total_cost} ₽)",
        f"Всего игроков: {total_players} чел.\n",
        f"💰 Полная игра ({total_hours:g} ч) — {full_player_cost} ₽ (чел: {full_players_count})"
    ]

    if partial_count > 0:
        lines.append("\n⏱ Неполное время:")
        for p in players:
            if not p["is_full"]:
                p_cost = math.ceil(p["cost"])
                lines.append(f"• {p['name']} ({p['hours']:g} ч) — {p_cost} ₽")

    lines.append(f"\n💳 Переводить сюда:\n{payment_info}")
    final_message = "\n".join(lines)

    # --- 7. РЕЗУЛЬТАТ И КНОПКА КОПИРОВАНИЯ ---
    st.markdown("---")
    header_col, btn_col = st.columns([1.1, 1.3], vertical_alignment="center")

    with header_col:
        st.markdown("**СООБЩЕНИЕ ДЛЯ ЧАТА**")

    with btn_col:
        escaped_text = json.dumps(final_message)
        copy_button_html = f"""
        <div style="margin: 0; padding: 0;">
            <button id="copy-btn" onclick="copyText()" style="
                width: 100%;
                padding: 10px 12px;
                background-color: #16a34a;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 700;
                cursor: pointer;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            ">
                📋 СКОПИРОВАТЬ ТЕКСТ СООБЩЕНИЯ
            </button>
        </div>

        <script>
        function copyText() {{
            const text = {escaped_text};
            const btn = document.getElementById('copy-btn');

            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(text).then(showSuccess).catch(fallbackCopy);
            }} else {{
                fallbackCopy();
            }}

            function fallbackCopy() {{
                const textArea = document.createElement("textarea");
                textArea.value = text;
                textArea.style.position = "fixed";
                textArea.style.left = "-9999px";
                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();
                try {{
                    document.execCommand('copy');
                    showSuccess();
                }} catch (err) {{
                    btn.innerText = '❌ Ошибка';
                    btn.style.backgroundColor = '#dc2626';
                }}
                document.body.removeChild(textArea);
            }}

            function showSuccess() {{
                btn.innerText = '✅ СКОПИРОВАНО!';
                btn.style.backgroundColor = '#0284c7';
                setTimeout(() => {{
                    btn.innerText = '📋 СКОПИРОВАТЬ ТЕКСТ СООБЩЕНИЯ';
                    btn.style.backgroundColor = '#16a34a';
                }}, 2500);
            }}
        }}
        </script>
        """
        components.html(copy_button_html, height=45)

    st.code(final_message, language=None)
