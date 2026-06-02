from bs4 import BeautifulSoup
import requests
import sys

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
session = requests.Session()

# URL for the login page
login_url = "https://www.love-shy.net/forum/ucp.php?mode=login"

response = session.get(login_url)

# print(response.cookies)

soup = BeautifulSoup(response.text, "html.parser")

redirect_input = soup.find("input", {"type": "hidden", "name": "redirect"})
creation_time_input = soup.find("input", {"type": "hidden", "name": "creation_time"})
form_token_input = soup.find("input", {"type": "hidden", "name": "form_token"})
sid_input = soup.find("input", {"type": "hidden", "name": "sid"})
redirect_input = soup.find("input", {"type": "hidden", "name": "redirect"})

# print(sid_input.get("value"))

# Create the payload with your login credentials and any other required fields
payload = {
    "username": user,
    "password": pw,
    "redirect": redirect_input.get("value"),
    "creation_time": creation_time_input.get("value"),
    "form_token": form_token_input.get("value"),
    "sid": sid_input.get("value"),
    "redirect": "index.php",
    "login": "Login",
}

# Perform the login
# with requests.Session() as s:
s = session
# print(s.cookies.get("phpbb3_p1u7n_u"))
# s.cookies.set("phpbb3_p1u7n_u", "804", domain=".love-shy.net/")
print(s.cookies)
p = s.post(login_url, data=payload)
print(s.cookies)
if "Logout" in p.text:
    print("We are in")
else:
    print("No Access")

# print the html returned or something more intelligent to see if it's a successful login page.
with open("login_response.html", "w", encoding="utf-8") as file:
    file.write(p.text)

# An authorised request.
r = s.get("https://www.love-shy.net/forum/viewforum.php?f=3")
with open("request_response.html", "w", encoding="utf-8") as file:
    file.write(r.text)

s.close()
# Now you're logged in and can make subsequent requests to access the forum content
