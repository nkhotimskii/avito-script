import argparse
import datetime
import re
import time

from bs4 import (
    BeautifulSoup,
    ResultSet,
    Tag
)
import pandas
import requests


parser = argparse.ArgumentParser(description="Парсер Авито")
parser.add_argument(
    "articles",
    nargs="+",
    help="Искомые артикулы"
)
parser.add_argument(
    "--loc",
    "-l",
    default="moskva_i_mo",
    help="Локация поиска"
)
parser.add_argument(
    "--type",
    "-t",
    default="zapchasti_i_aksessuary",
    help="Вид товара"
)

BASE_URL = "https://avito.ru"


def get_query_url_and_html(
    query: str,
    location: str,
    post_type: str
) -> tuple[str, str]:
    """Возвращает html поискового запроса."""
    url = f"{BASE_URL}/{location}/{post_type}?q={query}"
    response = requests.get(url)
    query_html = response.text
    return url, query_html


def get_query_posts_html(query_html: str) -> ResultSet:
    """Возвращает html объявлений."""
    soup = BeautifulSoup(
        query_html,
        "html.parser"
    )
    posts_html = soup.find_all(attrs={"data-marker": "item"})
    return posts_html


def get_new_query_posts_html(
    query_posts_html: ResultSet
) -> list[Tag]:
    """Фильтрует собранные объявления."""
    filtered_posts_html = []
    for query_post_html in query_posts_html:
        list_middle_block = query_post_html.find(
            "div",
            class_=re.compile("listMiddleBlock")
        )
        new = list_middle_block.find(
            "div",
            string=re.compile("Новое")
        )
        if new:
            filtered_posts_html.append(query_post_html)
    return filtered_posts_html


def get_posts_data(
    query_url: str,
    check_date: datetime.datetime,
    query_posts_html: list[Tag]
) -> list[dict]:
    """Возвращает данные объявлений."""
    posts_data = []
    for query_post_html in query_posts_html:
        list_middle_block = query_post_html.find(
            "div",
            class_=re.compile("listMiddleBlock")
        )
        delivery = list_middle_block.find(
            string=re.compile("Возможна доставка")
        ) is not None
        if delivery:
            continue
        try:
            text_with_article = list_middle_block.find(
                "p",
                attrs={"data-marker": "item-sp-params"}
            ).get_text()
            article = "".join((re.findall(
                r"[\dA-Za-z-]+",
                text_with_article
            ))).replace(
                "-",
                ""
            ).upper()
        except:
            article = None
        searched_article = query_url.split("?q=")[1]
        if article != searched_article:
            continue
        search_query = query_url.split("?q=")[1]
        text_with_price = query_post_html.find(
            "span",
            attrs={"data-marker": "item-price-value"}
        ).get_text()
        cleaned_text_with_price = text_with_price.replace(
            "\xa0",
            ""
        )
        cleaned_text_with_price_wo_space = "".join(
            cleaned_text_with_price.split(" ")
        )
        title = query_post_html.find(
            "a",
            attrs={"data-marker": "item-title"}
        ).get_text()
        price = re.findall(
            r"^\d+",
            cleaned_text_with_price_wo_space
        )
        price = price[0] if price else None
        try:
            price = int(price)
        except:
            # Не отбираем объявление без цены
            continue
        region = query_url.split("/")[-2]
        item_quality = "Новое" if (list_middle_block.find(
            "div",
            string=re.compile("Новое")
        )) else "Б/у"
        post_link = BASE_URL + query_post_html.find(
            "a",
            attrs={"data-marker": "item-title"}
        ).get("href")
        # Указывается во время сортировки
        price_place: int = None
        status = "Найдено"
        posts_data.append({
            "article": article,
            "search_query": search_query,
            "title": title,
            "price": price,
            "region": region,
            "item_quality": item_quality,
            "post_link": post_link,
            "price_place": price_place,
            "check_date": check_date,
            "status": status
        })
    return posts_data


def remove_duplicates(posts_data: list[dict]) -> list[dict]:
    """Удаляет дубликаты."""
    return list(dict((d['post_link'], d) for d in posts_data).values())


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


def select_top_results(
    sorted_posts_data: list[dict],
    select_number: int = 5
) -> list[dict]:
    """Отбирает только самые дешёвые позиции."""
    top_results = filter(
        lambda x: x["price_place"] <= select_number,
        sorted_posts_data
    )
    return top_results


if __name__ == "__main__":
    args = parser.parse_args()
    articles = args.articles
    location = args.loc
    post_type = args.type
    check_date = datetime.datetime.now()
    result = []
    no_article_data = set()
    for article in articles:
        url, query_html = get_query_url_and_html(
            article,
            location,
            post_type
        )
        query_posts_html = get_query_posts_html(query_html)
        if query_posts_html:
            new_query_posts_html = get_new_query_posts_html(query_posts_html)
            posts_data = get_posts_data(
                url,
                check_date,
                new_query_posts_html
            )
            if not posts_data:
                no_article_data.add(article)
            posts_data_wo_duplicates = remove_duplicates(posts_data)
            sorted_posts_data = sort_posts_data(posts_data_wo_duplicates)
            top_results = select_top_results(sorted_posts_data)
            result.extend(top_results)
        else:
            no_article_data.add(article)
        time.sleep(5)

    # Пишем csv-файл
    df = pandas.DataFrame(result)
    base_index = len(df)
    for idx, article in enumerate(no_article_data):
        df.loc[base_index + idx] = pandas.Series({
            "article": article,
            "status": "Не найдено"
        })
    csv_file = "result.csv"
    df.to_csv(
        csv_file,
        index=False,
        sep="|"
    )
