# Git и GitHub: как оформить сдачу

## 1. Подготовка

Распакуйте проект, откройте терминал в его корне и настройте свои данные:

```bash
git config --global user.name "Ваше Имя"
git config --global user.email "ваша-почта@example.com"
git config --global init.defaultBranch main
```

Проверьте, что Python и uv работают:

```bash
uv --version
uv sync
uv run python -m unittest discover -s tests -v
```

Большие файлы `m1m.txt`, `m10m.txt`, `m100m.txt`, каталог `.venv` и кеши в Git не добавляйте. Файл `uv.lock`, наоборот, нужен.

## 2. Создание истории коммитов

Ниже команды для macOS/Linux/Git Bash. В Windows PowerShell замените `cp источник назначение` на `Copy-Item источник назначение`.

Смысл последовательности: на теге `lab1` корневой `main.py` действительно содержит базовую версию, а дальше каждый этап lab2 меняет его отдельным коммитом. Все версии уже лежат в `versions/`, поэтому код заново писать не нужно.

### Начальный проект и lab0

```bash
git init -b main
git status
git add .gitignore .python-version pyproject.toml uv.lock data
git commit -m "Проект: окружение uv и материалы данных"

git add lab0
git commit -m "Lab0: решения и граничные тесты"
```

### Lab1: базовая версия

Временно поставьте базовую версию в корень:

```bash
cp versions/v1-dict/main.py main.py
git status
git add main.py versions/v1-dict README.md
git commit -m "Lab1: статистика станций в словаре"
git tag lab1
```

### Lab2: класс и последовательные версии

```bash
cp versions/v2-class/main.py main.py
cp versions/v2-class/stats.py stats.py
git add main.py stats.py versions/v2-class
git commit -m "StationStats: update, merge и свойства"

cp versions/v3-slots/main.py main.py
cp versions/v3-slots/stats.py stats.py
git add main.py stats.py versions/v3-slots
git commit -m "Оптимизация: меньше строковых операций и __slots__"

cp versions/v4-bytes/main.py main.py
cp versions/v4-bytes/stats.py stats.py
git add main.py stats.py versions/v4-bytes
git commit -m "Оптимизация: бинарное построчное чтение"

git add versions/v5-chunks
git commit -m "Эксперимент: чтение блоками байтов"

git add tests
git commit -m "Тесты округления, merge и всех версий"
git tag lab2
```

Теперь корневые `main.py` и `stats.py` соответствуют итоговой версии v4. Вариант v5 сохранён отдельно для исследования размера блока.

### Документация и lab3

```bash
git add ЗАЩИТА.md GIT_ИНСТРУКЦИЯ.md
git commit -m "Документация запуска и подготовка к защите"

git switch -c lab3
uv run lab3/analyze.py  # подставит реальные хеши версий в таблицу отчёта
git add lab3
git commit -m "Lab3: замеры, анализ, таблицы и графики"
```

Перед каждым `git add` полезно смотреть `git status`, а перед коммитом — `git diff --cached`. Не используйте сообщения `fix` или `asdf`: по методичке сообщение должно описывать одно законченное изменение.

## 3. Публикация на GitHub

Создайте **пустой** репозиторий без README и `.gitignore`. Например, `python-2026`. Затем подставьте свой логин:

```bash
git remote add origin git@github.com:ВАШ_ЛОГИН/python-2026.git
git push -u origin main
git push -u origin lab3
git push origin lab1 lab2
```

Если используете HTTPS:

```bash
git remote add origin https://github.com/ВАШ_ЛОГИН/python-2026.git
```

Пароль учётной записи для HTTPS не подходит: нужен Personal Access Token или вход через GitHub CLI. Для SSH заранее добавьте публичный ключ в GitHub.

Если репозиторий приватный, добавьте преподавателя в **Settings → Collaborators**. Если публичный, проверьте ссылку в приватном окне браузера.

## 4. Pull request и тег lab3

1. Откройте репозиторий на GitHub.
2. Нажмите **Compare & pull request** для ветки `lab3` в `main`.
3. В описании укажите: сравнение четырёх основных версий, 1/10/100 млн строк, пять размеров блока экспериментальной v5, пять чисел станций, профили, фазы и микробенчмарки.
4. Дождитесь замечаний; исправления делайте новыми коммитами в той же ветке:

```bash
git switch lab3
# изменили файлы
git add <изменённые файлы>
git commit -m "Lab3: уточнение выводов по замечаниям"
git push
```

5. После одобрения нажмите **Merge pull request**. Затем локально:

```bash
git switch main
git pull
git tag lab3
git push origin lab3
```

## 5. Проверка перед отправкой ссылки

```bash
git status
git log --oneline --decorate --graph --all
git ls-files | grep -E '(^|/)\.venv/|m100m\.txt|__pycache__' || true
```

Первая команда должна показать чистое состояние после коммита, вторая — осмысленную историю и теги, третья не должна вывести запрещённые файлы.

Дополнительно проверьте чистый клон:

```bash
cd ..
git clone <ссылка-на-ваш-репозиторий> clean-check
cd clean-check
uv sync
uv run python -m unittest discover -s tests -v
uv run lab3/analyze.py
```

Для демонстрации основной программы нужен локально сгенерированный входной файл:

```bash
uv run data/generate_measurements.py 100000 -o measurements_100k.txt
uv run main.py measurements_100k.txt > result.txt
head result.txt
```

После проверки удалите локальные большие файлы или оставьте их неотслеживаемыми — `.gitignore` уже настроен.
