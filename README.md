# Платформа онлайн-навчання (Online Learning Platform)

Монолітний вебзастосунок для організації онлайн-навчання: створення курсів, уроків, запису студентів, відстеження їхнього прогресу, проходження тестів, асинхронної обробки фонових задач та безпечної JWT-аутентифікації.

## Архітектура та структура проєкту
Проєкт реалізовано за суворою багатошаровою архітектурою з чітким розподілом відповідальностей:
- Controller / API Layer (views.py) — обробка HTTP-запитів, валідація через серіалізатори та повернення відповідей.
- Service Layer (services.py) — реалізація бізнес-логіки застосунку та перевірка вхідних даних.
- Repository & Data Layer (repositories.py, models.py) — абстракція доступу до даних та ORM-моделі Django (з урахуванням оптимізації та індексів).
- Async / Background Jobs (jobs.py) — керування фоновими асинхронними задачами у пам'яті за допомогою потоків.

### Доменна модель даних та ієрархія (Етап 5):
- User — користувачі системи з ролями (Admin, Teacher, Student), хешуванням паролів через `bcrypt`/Django та унікальним email.
- Course — навчальні курси, створені викладачами (з оптимізованим складеним індексом `(created_at, id)` та аннотацією кількості студентів).
- Lesson — уроки, що належать до конкретних курсів (`/api/courses/<course_id>/lessons/`).
- Quiz — тести до уроків (`/api/lessons/<lesson_id>/quizzes/`).
- Enrollment — записи студентів на курси.
- Progress — відстеження виконання уроків студентами.

## Технології
- Мова програмування: Python 3.11+
- Фреймворк: Django 5.x
- API: Django REST Framework (DRF)
- Автентифікація: `djangorestframework-simplejwt` (JWT, ротація токенів, Blacklist)
- Документація: drf-spectacular (Swagger UI з підтримкою Bearer схем)
- Фонові задачі: Threading & UUID (асинхронне виконання в пам'яті)
- База даних: SQLite / PostgreSQL

## Інструкція з локального запуску «з нуля»

Клонуйте репозиторій та перейдіть до папки проєкту:
git clone <url_вашого_репозиторію>
cd online_learning_platform

Створіть та активуйте віртуальне середовище Python для PowerShell:
python -m venv venv
.\venv\Scripts\Activate

Створіть та активуйте віртуальне середовище Python для CMD:
python -m venv venv
venv\Scripts\activate.bat

Створіть та активуйте віртуальне середовище Python для macOS або Linux:
python -m venv venv
source venv/bin/activate

Встановіть необхідні залежності:
pip install -r requirements.txt

Створіть та застосуйте міграції бази даних:
python manage.py makemigrations
python manage.py migrate

Створіть обліковий запис адміністратора:
python manage.py createsuperuser

Запустіть сервер розробки:
python manage.py runserver

## Перевірка працездатності та API

Адреса сервісу: http://127.0.0.1:8000/
Health Check endpoint: http://127.0.0.1:8000/health
Панель адміністратора: http://127.0.0.1:8000/admin/
Документація Swagger UI: http://127.0.0.1:8000/api/docs/

### Основні API ендпоінти (Етап 5):
- Реєстрація нового користувача: `POST /api/auth/register/`
- Отримання токенів (Login): `POST /api/auth/login/`
- Оновлення пари токенів (Refresh з ротацією): `POST /api/auth/refresh/`
- Вихід із системи (Logout з додаванням у Blacklist): `POST /api/auth/logout/`
- Перегляд поточного профілю (Me): `GET /api/auth/me/`
- Список та створення курсів (публічні або захищені через `IsAuthenticatedOrReadOnly`): `GET /api/courses/`, `POST /api/courses/`
- Деталі курсу та оновлення: `GET /api/courses/<id>/`, `PUT /api/courses/<id>/`, `DELETE /api/courses/<id>/`
- Управління обкладинками: `GET /api/courses/{id}/cover/`, `POST /api/courses/{id}/cover/`
- Створення уроку для курсу (вимагає JWT): `POST /api/courses/<course_id>/lessons/`
- Створення тесту для уроку (вимагає JWT): `POST /api/lessons/<lesson_id>/quizzes/`
- Запуск фонової задачі: `POST /api/jobs/start/`
- Перевірка статусу задачі: `GET /api/jobs/<job_id>/`

Перевірка через термінал за допомогою курла:
curl http://127.0.0.1:8000/health

Очікувана відповідь сервера:
{"status": "ok", "database": "healthy"}

## Попередні етапи та особливості розробки
- **Етап 3**: Інтегровано `drf-spectacular` (Swagger), реалізовано безпечне завантаження обкладинок курсів та додано інтеграційні тести.
- **Етап 4**: Вирішено проблеми дублювання моделей, додано складений індекс бази даних `(created_at, id)`, усунено помилки маршрутизації та реалізовано повноцінний асинхронний моніторинг фонових задач (`pending` -> `processing` -> `done`).
- **Етап 5**: Реалізовано stateless-аутентифікацію на основі JWT-токенів (`djangorestframework-simplejwt`), налаштовано короткочасні `access` токени (15 хв) та довгочасні `refresh` токени з ротацією і захистом через чорний список (`blacklist`). Захищено чутливі ендпоінти за допомогою `IsAuthenticated`.

## Stage 4 — виправлення у робочій версії stage-5

POST /api/courses/ з JWT створює курс, за наявності location отримує координати Geoapify та повертає job_id. Після commit БД задача потрапляє у чергу; GET /api/jobs/{job_id}/ повертає pending, processing, done або failed. Імітація підтвердження записується у журнал через 2 секунди. Черга локальна, не переживає перезапуск. PUT адреси оновлює координати. Без ключа або при відмові API координати null. Ключ GEOCODING_API_KEY задається у .env. Список курсів використовує prefetch_related.

Запуск Windows: py -3.11 -m venv venv; .\venv\Scripts\python.exe -m pip install -r requirements.txt; .\venv\Scripts\python.exe manage.py migrate; .\venv\Scripts\python.exe manage.py test; .\venv\Scripts\python.exe manage.py runserver.

## Stage 6 — авторизація та безпека

ПР17: STUDENT записується на курси, TEACHER створює та змінює власні курси, ADMIN керує будь-якими курсами та ролями. Ролі взаємовиключні (наявна модель етапу 5), superuser має адміністративні права. JWT містить role/authority, але сервер перевіряє актуальні права з БД, тому відкликання діє навіть для старого access token. Login/refresh оновлюють claims. Власник береться з request.user. Старі курси збережені. Для тесту створіть адміністратора `python manage.py createsuperuser`, увійдіть через JWT та надайте викладачу роль PUT /api/auth/users/{id}/teacher/. DELETE відкликає роль. GET/POST /api/courses/{id}/enrollments/ — читання дозволених записів / запис студента; повторний запис 409. Видалення курсів — тільки адміністратор.

ПР18: GET /api/courses/search/?title=... використовує Django ORM; перевірте O'Reilly та рядок ' OR '1'='1 (не повертає всі курси). GET /api/courses/{id}/card/ використовує автоматичне HTML-екранування Django. Оригінальний текст зберігається в БД та JSON. Вразливі маршрути не додані.

ПР19: увійдіть через /accounts/login/ як студент, відкрийте /api/courses/{id}/enroll-form/. Форма містить csrf_token; POST без токена дає 403 (Django), правильний — 200. JWT API залишився з Bearer, не cookie. Автоматизований тест перевіряє відсутність запису після відхилення.

ПР20: локальний HTTP залишається доступним для попередніх етапів. Для HTTPS встановіть mkcert із офіційного репозиторію https://github.com/FiloSottile/mkcert, виконайте `mkcert -install`, `mkdir certs`, `mkcert -cert-file certs/cert.pem -key-file certs/key.pem localhost 127.0.0.1`. Запустіть у PowerShell `python -m uvicorn online_learning_platform.asgi:application --host 127.0.0.1 --port 8443 --ssl-certfile certs/cert.pem --ssl-keyfile certs/key.pem`. Для HTTP redirect в іншому терміналі `$env:LOCAL_HTTPS_PORT='8443'; python manage.py runserver 8000`. `curl.exe -i http://localhost:8000/health` має дати 307. Не вимикайте перевірку сертифіката. Для CORS запустіть `python -m http.server 3000 --directory demo_client`, відкрийте http://localhost:3000, натисніть обидві кнопки; повторіть на 3001 (інший термінал) — браузер відхилить читання. У Network перевірте OPTIONS та GET. Заголовки перевірте на HTTPS /health та /missing/. HSTS 30 днів лише при DJANGO_DEBUG=0; production потребує DJANGO_SECRET_KEY, правильного домену та TLS. Uvicorn не обслуговує Django static автоматично; для демонстрації використовуйте API та demo_client.

Перевірка: `python manage.py migrate`, `python manage.py check`, `python manage.py test`. Результати виконання потрібно зафіксувати локально; у середовищі підготовки Django відсутній. Не публікуйте .env, токени, приватні ключі. Створіть stage-6 командою `git switch -c stage-6` (якщо гілка ще не існує), після перевірки `git add -A`, `git commit -m "Implement stage 6 security"`, `git push -u origin stage-6`, створіть Pull Request у GitHub. 

## Етап 7 — Google OAuth

Див. [інструкцію та чекліст](STAGE7.md). Google OAuth використовує authorization code, state, correlation cookie та PKCE S256; після перевірки UserInfo видаються локальні JWT SimpleJWT. Google access token не зберігається.
