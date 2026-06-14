# Demo Exam App

Приложение для ДЭ БУ по специальности 09.02.07: магазин обуви, авторизация, роли, товары, заказы и SQLite-БД.

## Требования

- Python 3.10 или новее.
- В runtime используются только стандартные библиотеки Python: `tkinter`, `sqlite3`, `zipfile`, `xml`.
- Для сборки `.exe` нужен только PyInstaller как внешний инструмент сборки.

## Первый запуск

Из папки `demo-ex-app` выполните:

```bash
python import_data.py
python main.py
```

`import_data.py` создает `data/shop.db`, копирует ресурсы в `assets/` и импортирует таблицы из:

```text
../Прил_ОЗ_КОД 09.02.07-2-2026/БУ/Модуль 1/Прил_2_ОЗ_КОД 09.02.07-2-2026-М1/import
```

## Роли

- Гость: просмотр товаров без поиска, сортировки и фильтрации.
- Авторизированный клиент: просмотр товаров без поиска, сортировки и фильтрации.
- Менеджер: поиск, фильтр по поставщику, сортировка по количеству на складе, просмотр заказов.
- Администратор: все функции менеджера, добавление/редактирование/удаление товаров и заказов.

Логины и пароли импортируются из `user_import.xlsx`.

## Сборка exe на Windows

Создайте виртуальное окружение и установите PyInstaller:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install pyinstaller 
python import_data.py
pyinstaller --noconfirm --windowed --name DemoExamApp --icon assets\Icon.ico --add-data "assets;assets" --add-data "data;data" main.py
```

Готовый файл будет в:

```text
dist\DemoExamApp\DemoExamApp.exe
```

Если нужен один файл:

```bat
pyinstaller --noconfirm --onefile --windowed --name DemoExamApp --icon assets\Icon.ico --add-data "assets;assets" --add-data "data;data" main.py
```

## Диаграмма базы данных

Сгенерировать Mermaid ER-диаграмму:

```bash
python export_db_diagram.py > db_diagram.mmd
```

Файл `db_diagram.mmd` можно открыть в редакторе с поддержкой Mermaid или вставить в Markdown:

```markdown
```mermaid
содержимое db_diagram.mmd
```
```

Альтернативный вариант: открыть `data/shop.db` в DB Browser for SQLite и посмотреть структуру таблиц во вкладке Database Structure.

## Ограничение по изображениям

Проект намеренно не использует Pillow. Стандартный Tkinter стабильно работает с PNG/GIF, но JPEG зависит от сборки Tcl/Tk. Поэтому JPG-файлы товаров сохраняются и учитываются в БД, а при невозможности отображения используется заглушка `picture.png`.
