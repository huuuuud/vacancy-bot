import requests
import urllib.parse
import time
import os

# === НАСТРОЙКИ ===
BOT_TOKEN = os.environ.get('BOT_TOKEN')
CHAT_ID = os.environ.get('CHAT_ID')

MY_CRITERIA = "ВАЖНО: если в вакансии есть ХОТЯ БЫ ОДИН из навыков (IDEF0, DFD, IDEF3, BPMN, UML, SQL, Excel) ИЛИ должность содержит слово аналитик/аналитика — это ПОДХОДИТ. Ищу: аналитик, junior, стажер. НЕ подходят только: продажи, кассир, курьер, охрана, грузчик, водитель, ручной труд."

def get_vacancies(params):
    # ЗАГЛУШКА: когда придёт Client Secret от hh.ru, заменим на реальный запрос
    return {
        "found": 3,
        "items": [
            {
                "name": "Бизнес-аналитик",
                "alternate_url": "https://hh.ru/vacancy/111111111",
                "area": {"name": "Красноярск"},
                "salary": {"from": 90000, "to": 130000, "currency": "RUR"},
                "snippet": {"requirement": "Опыт моделирования бизнес-процессов (IDEF0, DFD)."},
                "published_at": "2026-12-24T10:00:00+0300"
            },
            {
                "name": "Продавец-кассир",
                "alternate_url": "https://hh.ru/vacancy/222222222",
                "area": {"name": "Москва"},
                "salary": {"from": 40000, "to": None, "currency": "RUR"},
                "snippet": {"requirement": "Опыт не требуется."},
                "published_at": "2026-12-25T08:00:00+0300"
            },
            {
                "name": "Системный аналитик (младший)",
                "alternate_url": "https://hh.ru/vacancy/333333333",
                "area": {"name": "Санкт-Петербург"},
                "salary": {"from": 80000, "to": 120000, "currency": "RUR"},
                "snippet": {"requirement": "Понимание UML/BPMN, SQL, студент или без опыта."},
                "published_at": "2026-12-25T09:00:00+0300"
            }
        ]
    }

def ai_filter(vacancy):
    prompt = (
        f"Ты — фильтр вакансий. Профиль: {MY_CRITERIA}\n"
        f"Вакансия: {vacancy['name']}. Требования: {vacancy['snippet']['requirement']}\n"
        f"Ответь ОДНОЙ строкой: PASS - <причина>  ИЛИ  FAIL - <причина>"
    )
    url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt) + "?model=openai&seed=7"
    text = ""
    try:
        time.sleep(3)
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            text = r.text.strip()
    except Exception:
        text = ""
    if (not text) or ("404" in text) or ("not found" in text.lower()):
        name = vacancy['name'].lower()
        bad  = any(w in name for w in ["продавец","кассир","курьер","охрана","грузчик","водитель"])
        good = any(w in name for w in ["аналитик","бизнес","системный","данных"])
        if bad and not good:
            return "FAIL", "мусор (резерв)"
        if good:
            return "PASS", "похоже на аналитика (резерв)"
        return "?", "ИИ не ответил"
    up = text.upper()
    return ("PASS" if ("PASS" in up and "FAIL" not in up) else ("FAIL" if "FAIL" in up else "?")), text

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})

# === ЗАПУСК ===
data = get_vacancies({'text': 'Аналитик'})
print(f"Найдено {data['found']} вакансий. Анализируем...\n")

passed = []
for v in data['items']:
    verdict, reason = ai_filter(v)
    icon = {"PASS":"✅","FAIL":"❌"}.get(verdict,"⚪")
    print(f"{icon} {v['name']} — {reason}")
    if verdict == "PASS":
        passed.append(v)

if passed:
    msg = "🔥 <b>Подходящие вакансии:</b>\n\n"
    for v in passed:
        s = v['salary']
        sal = f"{s['from']}-{s['to']}" if s['to'] else f"от {s['from']}"
        msg += f"🔹 <b>{v['name']}</b>\n"
        msg += f"   📍 {v['area']['name']} | 💰 {sal} руб.\n"
        msg += f"   📋 {v['snippet']['requirement']}\n"
        msg += f"   🔗 {v['alternate_url']}\n\n"
    send_to_telegram(msg)
    print(f"\n✅ Отправлено {len(passed)} вакансий в Telegram!")
else:
    send_to_telegram("😔 Сегодня подходящих вакансий не найдено.")
    print("\nНичего не подошло. Сообщение отправлено в Telegram.")
