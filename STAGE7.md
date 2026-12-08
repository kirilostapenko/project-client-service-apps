# Етап 7. Зовнішня автентифікація (OAuth)

## Запуск (PowerShell, корінь проєкту)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test apps.courses.test_stage7
```

## Google Cloud Console

1. https://console.cloud.google.com/ — New project → Online Learning Platform.
2. Google Auth Platform → Get started → App name: Online Learning Platform; власні support/contact email; Audience: External.
3. Audience → Test users → додайте свій Google-акаунт. Data Access → openid, userinfo.email, userinfo.profile.
4. Clients → Create client → Web application → Authorized redirect URIs: `https://localhost:8443/auth/google/callback` (без кінцевого слеша). JavaScript origins залиште порожнім. Free Trial не потрібний.
5. Скопіюйте `.env.example` у `.env` (якщо `.env` вже є, доповніть його), встановіть GOOGLE_ENABLED=1, GOOGLE_CLIENT_ID та GOOGLE_CLIENT_SECRET. Не публікуйте секрети.

## HTTPS

Використайте наявні локальні сертифікати етапу 6 або створіть довірений сертифікат localhost за допомогою mkcert:

```powershell
mkdir certs
mkcert -install
mkcert -cert-file certs/localhost.pem -key-file certs/localhost-key.pem localhost 127.0.0.1
python -m uvicorn online_learning_platform.asgi:application --host 127.0.0.1 --port 8443 --ssl-certfile certs/localhost.pem --ssl-keyfile certs/localhost-key.pem
```

mkcert необхідно встановити окремо, якщо його немає. Відкрийте https://localhost:8443/auth/google/login у браузері, не через Swagger. Після вибору Google-акаунта очікується JSON з access та refresh. Для звичайних API-запитів використовуйте власний access JWT. Swagger: https://localhost:8443/api/docs/.

## Ручні перевірки (очікування, не фактичні результати)

| № | Дія | Очікування |
|---|---|---|
| 1 | Звичайний POST /api/auth/login/ | 200, пара JWT |
| 2 | GET /auth/google/login | 302 до Google, state, PKCE S256, cookie |
| 3 | Новий Google-акаунт | 200, access/refresh, STUDENT |
| 4 | GET /api/auth/me/ з access | 200, локальний ID |
| 5 | Повторний Google-вхід | Той самий ID, роль і хеш |
| 6 | POST /api/auth/refresh/ | 200, оновлення JWT |
| 7 | POST /api/auth/logout/ з Bearer і refresh | 204; refresh більше не працює |
| 8 | Callback без state/cookie | 400 |
| 9 | Відмова на екрані Google | 400 |
| 10 | Інший Google-акаунт з email існуючого локального користувача | 409, без об’єднання |
| 11 | GOOGLE_ENABLED=0, перезапуск | Google login 503; парольний вхід працює |
| 12 | GOOGLE_ENABLED=1 без секрету | Помилка запуску |
| 13 | Непідтверджений email або збій Google (mock) | 400 |
| 14 | Довільний пароль Google-користувача | 401 |

У Django поле google_id nullable та unique; роль STUDENT відповідає Attendee у методичці. Випадковий пароль зберігається як bcrypt_sha256-хеш. Google-вхід не створює Django login-сеанс; cookie потрібна тільки для кореляції OAuth. Локальний парольний вхід зберігає формат username/password.

Звіт: додайте фактичні результати, скриншоти без токенів/секретів, посилання на Pull Request stage-7 та діалог з AI. Для повного бала потрібен захист.
