*Для запуска проекта необходимо установить менеджер пакетов uv:* \
https://docs.astral.sh/uv/getting-started/installation \
*Установить зависимости:*
```bash
uv sync
```
*Запустить скрипт:*
```bash
uv run python3 avito_script.py [список артикулов через пробел] [-l место поиска (опционально)] [-t вид товара (опционально)]
```
*Примеры использования:*
```bash
uv run python3 avito_script.py 223112R020 233002F700
```
```bash
uv run python3 avito_script.py 223112R020 233002F700 -l moskva_i_mo -t zapchasti_i_aksessuary
```
*Список зависимостей:*
```txt
bs4>=0.0.2
pandas>=3.0.5
requests>=2.34.2
```
*Работа скрипта*: \
Сортировка по цене вшита в скрипт. После сортировки присваивается порядковый \
номер по возрастанию цены.
```python
def sort_posts_data(posts_data_wo_duplicates: list[dict]) -> list[dict]:
    """Сортирует данные объявлений."""
    sorted_posts_data = sorted(
        posts_data_wo_duplicates,
        key=lambda x: (
            x["price"] is None,
            x["price"]
        )
    )
    for i, post_data in enumerate(sorted_posts_data):
        sorted_posts_data[i]["price_place"] = i + 1
    return sorted_posts_data
```
Отбор только новых позиций также вшит. Он осуществляется по наличию ярлыка \
"Новое" в объявлении.
```python
new = list_middle_block.find(
    "div",
    string=re.compile("Новое")
)
if new:
    filtered_posts_html.append(query_post_html)
```
Регион задаётся через аргумент при запуске, но иногда попадаются объявления \
с других регионов. Они отсеиваются путём проверки наличия ярлыка о возможной \
доставке.
```python
delivery = list_middle_block.find(
    string=re.compile("Возможна доставка")
) is not None
if delivery:
    continue
```
При задании аргументов название региона и вид товара указываются как в ссылке Авито:
```bash
uv run python3 avito_script.py 223112R020 233002F700 -l moskva_i_mo -t zapchasti_i_aksessuary
```
Полученные ссылки: \
https://www.avito.ru/moskva_i_mo/zapchasti_i_aksessuary?q=223112R020 \
https://www.avito.ru/moskva_i_mo/zapchasti_i_aksessuary?q=233002F700
