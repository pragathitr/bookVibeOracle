# config.py
GOOGLE_BOOKS_API_KEY = "AIzaSyCrW_sy38dDTBQsyPDu9F2ZR9wic-kToGQ"

# Goodreads lists to scrape (we'll start with a few good ones)
GOODREADS_LISTS = [
    "https://www.goodreads.com/list/show/1.Best_Books_Ever",
    "https://www.goodreads.com/list/show/172.Dark_Academia",
    "https://www.goodreads.com/list/show/43105.Unhinged_Women",
    "https://www.goodreads.com/list/show/264.Books_That_Everyone_Should_Read_At_Least_Once",
]

# Scraping settings
BOOKS_PER_LIST = 50  # Start small
REVIEWS_PER_BOOK = 5  # Top reviews
REQUEST_DELAY = 2  # Seconds between requests (be nice to Goodreads)

# Output
OUTPUT_FILE = "books_data.json"
