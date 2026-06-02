from bs4 import BeautifulSoup
import requests
import requests
import time
import logging
import os
import datetime
from urllib.parse import urljoin
import sys
import traceback

# Get the current date and time
current_datetime = datetime.datetime.now()
formatted_datetime = current_datetime.strftime("%Y-%m-%d_%H-%M-%S")

# Create a unique log file name with the current date and time
log_filename = f"scrapper_{formatted_datetime}.log"

# Create a subfolder for logs
log_subfolder = "LoveShyLogs"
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
data_subfolder = "LoveShyData"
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
    "/forum/viewforum.php?f=2",  # Open Forum
    "/forum/viewforum.php?f=3",  # Support Forum
    "/forum/viewforum.php?f=4",  # The Cage
    "/forum/viewforum.php?f=7",  # Off Topic
    "/forum/viewforum.php?f=6",  # Information
    # "/forum/viewforum.php?f=2&start=100",  # For Example, any forums page can be used as entrypoint
]


try:
    from secrets_local import LOVE_SHY_USERNAME as user, LOVE_SHY_PASSWORD as pw
except ImportError as exc:
    raise RuntimeError(
        "Create secrets_local.py with LOVE_SHY_USERNAME and LOVE_SHY_PASSWORD."
    ) from exc

if not user or not pw or user == "REPLACE_ME" or pw == "REPLACE_ME":
    raise RuntimeError(
        "Set LOVE_SHY_USERNAME and LOVE_SHY_PASSWORD in secrets_local.py."
    )

# Set up the session
s = requests.Session()

# URL for the login page
login_url = "https://www.love-shy.net/forum/ucp.php?mode=login"

response = s.get(login_url)

soup = BeautifulSoup(response.text, "html.parser")

redirect_input = soup.find("input", {"type": "hidden", "name": "redirect"})
creation_time_input = soup.find("input", {"type": "hidden", "name": "creation_time"})
form_token_input = soup.find("input", {"type": "hidden", "name": "form_token"})
sid_input = soup.find("input", {"type": "hidden", "name": "sid"})
redirect_input = soup.find("input", {"type": "hidden", "name": "redirect"})
sid = sid_input.get("value")

# Create the payload with your login credentials and any other required fields
payload = {
    "username": user,
    "password": pw,
    "redirect": redirect_input.get("value"),
    "creation_time": creation_time_input.get("value"),
    "form_token": form_token_input.get("value"),
    "sid": sid,
    "redirect": "index.php",
    "login": "Login",
}

time.sleep(1)
# Perform the login
p = s.post(login_url, data=payload)
with open("login_response.html", "w", encoding="utf-8") as file:
    file.write(p.text)

if "Logout" in p.text:
    print("We are in")
else:
    print("No Access")
    sys.exit(1)


# Max wait time formula: 2^max_retries * 0.01s. Ergo 16 retries equal ~655s or ~11m
def getURL(url, max_retries=16):
    for retry in range(max_retries):
        joined = urljoin("https://www.love-shy.net", url)
        page = s.get(urljoin("https://www.love-shy.net", url))

        if page.status_code == 200:
            # print("https://www.love-shy.net/" + url)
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


def findNextPage(html, url):
    content = html.find("div", {"class": "pagination"})
    if content is None:
        return None
    arrow = content.find("li", {"class": "arrow next"})
    if arrow is None:
        return None
    else:
        time.sleep(0.05)
        return arrow.find("a", {"class": "button button-icon-only"})


def findMessages(thread, max_retries=8):
    thread_url = thread["href"]

    for _ in range(max_retries):
        html = getURL("forum/" + thread_url)
        try:
            messages = html.find_all(
                "div",
                {
                    "class": [
                        "post has-profile bg2",
                        "post has-profile bg1",
                        "post has-profile bg2 unreadpost",
                        "post has-profile bg1 unreadpost",
                    ]
                },
            )
            return html, messages
        except Exception as e:
            logging.error(f"Error finding Messages: {thread_url}\nError: {e}")
            time.sleep(1)
    return html, None


def threadCrawler(thread, threadName):
    html, messages = findMessages(thread)

    if messages is None:
        return findNextPage(html, thread["href"])

    for item in messages:
        text = item.find("div", {"class": "content"})
        cleanText = text.text.replace("\n", " ")
        username = item.find("a", {"class": ["username", "username-coloured"]}).text
        date = item.find("time").text
        joined = (
            item.find("dd", {"class": "profile-joined"}).text.split(":", 1)[1].strip()
        )
        posts = item.find("dd", {"class": "profile-posts"}).find("a").text

        writer.writerow(
            [
                threadName,
                username,
                date,
                joined,
                posts,
                cleanText,
            ]
        )

    # open next page in thread
    return findNextPage(html, thread["href"])


def findThreads(url, max_retries=8):
    for _ in range(max_retries):
        html = getURL(url)
        try:
            titles = html.find_all("li", {"class": ["row bg1", "row bg2"]})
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
        thread = title.find("a", {"class": "topictitle"})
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
        forumPage = urljoin("forum/", newNext["href"])
        logging.info("<<<<Next Page: " + forumPage + " >>>>")
        print(">>>Next Page: " + forumPage)
        return forumPage
    else:
        return None


try:
    for forum in forums:
        logging.info("<<<<EntryPoint: " + forum + " >>>>")
        print(">>> Entry Point:" + forum)
        nextForumPage = pageCrawler(forum)
        while nextForumPage != None:
            nextForumPage = pageCrawler(nextForumPage)
except Exception as e:
    # Handle exceptions if needed
    logging.error(f"An Error occured\nError: {e}")
    traceback.print_exc()
    print("An error occurred:", e)
finally:
    s.close()

print(">>>Scrabbing completed")
logging.info(">>>Scrabbing completed<<<")

logging.shutdown()
