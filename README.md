# Clinic CRM

אפליקציית CRM סטטית לניהול קליניקה: קטלוג טיפולים, מחירים, משכי טיפול וקביעת תורים ללקוחות.

## מה יש בפרויקט

- מסך תורים ליצירת פגישה חדשה לפי טיפול, תאריך, שעה ופרטי לקוח.
- תצוגת סיכום מהירה של תורים עתידיים, תורים להיום ומספר הטיפולים בקטלוג.
- בחירת טיפול באמצעות כפתורי קטגוריות וצ'יפים.
- חיפוש טיפולים בזמן יצירת תור ובמסך ניהול הקטלוג.
- בחירת שעה מהירה במרווחים של 15 דקות, בין 09:00 ל-18:00.
- רשימת תורים ממוינת לפי תאריך ושעה, כולל סימון תורים שעברו.
- אזהרה כאשר מנסים לשמור תור נוסף באותו תאריך ושעה.
- מסך ניהול טיפולים ומחירים.
- עריכת שם טיפול, קטגוריה, מחיר ומשך טיפול.
- הוספת טיפולים חדשים או טיפולים מוכנים מראש.
- ייבוא וייצוא נתונים כקובץ JSON לגיבוי.
- שמירת טיפולים ותורים ב-Supabase עם גיבוי מקומי ב-`localStorage`.

## מבנה הקבצים

```text
clinic-crm/
├── backend/
│   ├── Dockerfile
│   ├── main.py
│   ├── railway.toml
│   └── requirements.txt
├── frontend/
│   ├── Dockerfile
│   ├── default.conf.template
│   ├── index.html
│   ├── railway.toml
│   └── styles.css
├── supabase/
└── README.md
```

## הרצה

לשימוש רגיל עם חלון `Consultant` צריך שרת FastAPI קטן, כדי שמפתח ה-OpenAI לא ייחשף בדפדפן.

התקנה:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

הגדירו מפתח API בקובץ `.env` לפי `.env.example`:

```text
OPENAI_API_KEY=your_openai_api_key_here
```

הרצה:

```bash
uvicorn backend.main:app --reload --port 3000
```

ה-frontend נפרס בנפרד דרך Nginx ב-Railway ומעביר בקשות `/api` ל-backend.

בלי `.env`, האתר עדיין נטען, אבל חלון `Consultant` יחזיר הודעה שחסר `OPENAI_API_KEY`.

לסנכרון הנתונים עם Supabase הוסיפו ל-`.env`:

```text
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SECRET_KEY=your_server_only_secret_key
```

המפתח הסודי נשאר בשרת FastAPI ואינו נשלח לדפדפן.

## שימוש בסיסי

1. במסך `Appointments` בוחרים טיפול מתוך הצ'יפים.
2. בוחרים תאריך ושעה, או משתמשים בכפתורי הקיצור.
3. ממלאים שם לקוח, טלפון והערות.
4. לוחצים `Save appointment`.
5. במסך `Procedures & prices` אפשר לעדכן את קטלוג הטיפולים, המחירים והקטגוריות.
6. בחלון `Consultant` אפשר לשאול על סוגי טיפולים, מחירים, מה כל טיפול כולל, והמלצה לפי בעיית לקוח. הסוכן משתמש בקטלוג הטיפולים העדכני ששמור בדפדפן.

## חיבור Telegram

השרת כולל webhook לבוט Telegram באותו יועץ:

```text
POST /api/telegram/webhook
```

הוסיפו ל-`.env`:

```text
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_WEBHOOK_SECRET=choose_a_random_secret
```

הריצו את FastAPI:

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 3000
```

לבדיקה מקומית צריך URL ציבורי עם HTTPS, למשל:

```bash
ngrok http 3000
```

אחרי ש-ngrok נותן URL, רשמו webhook ב-Telegram:

```bash
curl -X POST "https://api.telegram.org/botYOUR_TELEGRAM_BOT_TOKEN/setWebhook" \
  -d "url=https://YOUR_NGROK_DOMAIN/api/telegram/webhook" \
  -d "secret_token=choose_a_random_secret"
```

אם לא משתמשים ב-`TELEGRAM_WEBHOOK_SECRET`, אפשר להשאיר אותו ריק ולהסיר את `secret_token` מהפקודה.

## גיבוי ושחזור

הנתונים נשמרים מקומית בדפדפן שבו משתמשים. כדי לשמור גיבוי:

- לחצו `Export JSON` כדי להוריד קובץ `clinic-crm-backup.json`.
- לחצו `Import JSON` כדי לשחזר נתונים מקובץ גיבוי.

שימו לב: מחיקת נתוני האתר בדפדפן עלולה למחוק את התורים והטיפולים שנשמרו.

## טכנולוגיות

- HTML
- CSS
- JavaScript
- Python
- FastAPI
- OpenAI Python SDK
- Supabase Postgres
- Browser LocalStorage fallback

## הערות

התורים והטיפולים נשמרים ב-Supabase ומסתנכרנים דרך שרת FastAPI. אין עדיין מסך התחברות משתמשים, ולכן יש להגן על פריסת השרת לפני חשיפה ציבורית.
