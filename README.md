# Mini-Service

Учебный проект по дисциплине «DevOps инженерия».

Mini-Service — небольшой веб-сервис коротких ссылок (URL shortener) с REST API.
Пользователь отправляет длинную ссылку и получает короткий код, по которому
сервис перенаправляет на исходный адрес.

## Технологии
- Python 3 (только стандартная библиотека)
- Git, GitHub, GitLab CI, Jenkins

## Запуск
```
PORT=8080 python3 app.py
```
Порт задаётся переменной окружения PORT (по умолчанию 8000).

Тесты: `python3 -m unittest -v`

## API
| Метод | Путь | Описание |
|---|---|---|
| GET | /health | Проверка состояния |
| POST | /api/links | Создать короткую ссылку `{"url": "..."}` |
| GET | /api/links | Список ссылок |
| GET | /api/links/<code> | Информация о ссылке |
| DELETE | /api/links/<code> | Удаление ссылки |
| GET | /api/stats | Статистика: число ссылок и переходов |
| GET | /<code> | Переход по короткой ссылке (302) |

## CI/CD
- GitLab CI: `.gitlab-ci.yml`, стадии build → test → deploy (deploy только для main).
- Jenkins: `Jenkinsfile`, стадии Checkout → Build → Test → Deploy, запуск по webhook из GitHub.

### Локальный Jenkins и webhook
```
brew install jenkins-lts cloudflared
brew services start jenkins-lts                     # http://localhost:8080
cloudflared tunnel --url http://localhost:8080      # публичный адрес для GitHub
```
Webhook GitHub: Settings → Webhooks → `https://<адрес-туннеля>/github-webhook/`, событие push.
Задачи Jenkins: `mini-service-freestyle` (ветка dev), `mini-service-pipeline` (Jenkinsfile, ветка main).
После смены ветки в задаче Pipeline первую сборку нужно запустить вручную (Build Now): опрос по webhook сравнивает изменения с веткой последней сборки.

## Команда и роли
| Участник | Роль | Зона ответственности |
|---|---|---|
| Капбасов А. Ш. | Team Lead / Maintainer | merge в main и dev, релизы, CI/CD |
| Участник 2 (ФИО) | Developer | разработка API, feature-ветки |
| Участник 3 (ФИО) | Developer / QA | тесты, code review |

## Git Workflow
Используется упрощённый Git Flow:
- `main` — стабильная версия, только через merge из `dev` (релиз);
- `dev` — ветка интеграции, сюда вливаются готовые задачи;
- `feature/<кратко-о-задаче>` — новая функциональность, создаётся от `dev`;
- `fix/<кратко>` — исправление ошибок, создаётся от `dev` (hotfix — от `main`).

Правила:
1. Прямые коммиты в `main` и `dev` запрещены — только Pull/Merge Request.
2. Для merge нужен минимум 1 approve от другого участника и зелёный CI.
3. Сообщения коммитов: `feat:`, `fix:`, `docs:`, `test:`, `ci:` + краткое описание.
4. Перед PR ветка обновляется из `dev`, конфликты решает автор ветки.
5. Задача закрывается коммитом со ссылкой `Closes #N`.
