from bs4 import BeautifulSoup
import requests
import time
import logging
import os

import datetime

# Get the current date and time
current_datetime = datetime.datetime.now()
formatted_datetime = current_datetime.strftime("%Y-%m-%d_%H-%M-%S")

# Create a unique log file name with the current date and time
log_filename = f"scrapper_{formatted_datetime}.log"

# Create a subfolder for logs
log_subfolder = "incelsLogs"
if not os.path.exists(log_subfolder):
    os.makedirs(log_subfolder)

# Configure logging
logging.basicConfig(
    filename=os.path.join(log_subfolder, log_filename),  # Specify the log file name
    level=logging.INFO,  # Set the minimum level to log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    format="%(asctime)s - %(levelname)s - %(message)s",  # Specify the log message format
)

# from selenium import webdriver
# from webdriver_manager.chrome import ChromeDriverManager
import csv

# Create a subfolder for data
data_subfolder = "incelsData"
if not os.path.exists(data_subfolder):
    os.makedirs(data_subfolder)

data_filename = f"data_{formatted_datetime}.csv"
csv_file_path = os.path.join(data_subfolder, data_filename)

# CSV writer Init
out = open(csv_file_path, "w", newline="", encoding="utf-8")
writer = csv.writer(out)
header = ["threadname", "username", "date", "joined", "posts", "text", "altText"]
writer.writerow(header)

# entrypoints for crawling
forums = [
    # "/forums/the-incel-awards.32/",
    # "/forums/must-read-content.23/",
    # "/forums/inceldom-discussion.2/",
    # "/forums/the-lounge.4/",
    "/forums/inceldom-discussion.2/page-3",  # For Example, any forums page can be used as entrypoint
]


def getURL(
    url, max_retries=16
):  # Max wait time formula: 2^max_retries * 0.01s. Ergo 16 retries equal ~655s or ~11m
    for retry in range(max_retries):
        page = requests.get("https://incels.is" + url)

        if page.status_code == 200:
            # print("https://incels.is" + url)
            return BeautifulSoup(page.text, "html.parser")
        elif page.status_code == 429:  # Rate limit exceeded
            warningText = (
                "Rate limit exceeded. Retrying after delay of" + (2**retry) / 10 + "s"
            )
            logging.warning(warningText)
            print(warningText)
            time.sleep((2**retry) / 10)  # Exponential backoff
        else:
            print("Other error occurred. Exiting.")
            break
    return None


def findMessages(thread, max_retries=8):
    thread_url = thread["href"]

    for _ in range(max_retries):
        html = getURL(thread_url)
        try:
            messages = html.find_all("div", {"class": "message-inner"})
            return html, messages
        except Exception as e:
            logging.error(f"Error finding Messages: {thread_url}\nError: {e}")
            time.sleep(1)
    return html, None


def findNextPage(html, url):
    try:
        content = html.find("div", {"class": "p-body-pageContent"})
        newNext = content.find("a", {"class": "pageNav-jump pageNav-jump--next"})
    except Exception as e:
        logging.error(f"Error finding next Thread/Page: {url}\nError: {e}")
        return None

    if newNext is not None:
        time.sleep(0.05)
        return newNext
    else:
        return None


def threadCrawler(thread, threadName):
    html, messages = findMessages(thread)

    if messages is None:
        return findNextPage(html, thread["href"])

    for item in messages:
        text = item.find("div", {"class": "bbWrapper"})
        cleanText = (
            text.text.strip().replace("\n", " ").replace("Click to expand...", " ")
        )
        username = item.find("span", {"class": "username"}).text
        date = item.find("time", {"class": "u-dt"}).text
        extra = item.find("div", {"class": "message-userExtras"})
        if extra is not None:
            dd = extra.find_all("dd")
            joined = dd[0].text
            posts = dd[1].text
        else:
            joined, posts = "", ""
        images = text.find_all("img")
        altText = ""
        if len(images) > 0:
            for img in images:
                if img.has_attr("alt"):
                    altText += img["alt"]

        writer.writerow(
            [
                threadName,
                username,
                date,
                joined,
                posts,
                cleanText,
                altText,
            ]
        )
    # open next page in thread
    return findNextPage(html, thread["href"])


def findThreads(url, max_retries=8):
    for _ in range(max_retries):
        html = getURL(url)
        try:
            titles = html.find_all("div", {"class": "structItem-title"})
            return html, titles
        except Exception as e:
            logging.error(f"Error finding Threads: {url}\nError: {e}")
            time.sleep(1)
    return html, None


def pageCrawler(adress):
    # find and crawl all Threads
    html, titles = findThreads(adress)

    if titles is None:
        return findNextPage(html, adress)

    for title in titles:
        thread = title.find("a", {"class": ""})
        time.sleep(0.05)
        # logging.info(thread.text)
        print("   " + thread.text)
        nextThreadPage = thread
        while nextThreadPage != None:
            nextThreadPage = threadCrawler(nextThreadPage, thread.text)

    # find next page
    newNext = findNextPage(html, adress)
    if newNext is not None:
        time.sleep(0.05)
        forumPage = newNext["href"]
        logging.info("<<<<Next Page: " + forumPage + " >>>>")
        print(">>>Next Page: " + forumPage)
        return forumPage
    else:
        return None


for forum in forums:
    logging.info("<<<<EntryPoint: " + forum + " >>>>")
    print(">>> Entry Point:" + forum)
    nextForumPage = pageCrawler(forum)
    while nextForumPage != None:
        nextForumPage = pageCrawler(nextForumPage)

print(">>>Scrabbing completed")
logging.info("Scrabbing completed")


logging.shutdown()
