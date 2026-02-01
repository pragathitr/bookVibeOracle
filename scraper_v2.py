# scraper_v2.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import requests
import time
import config
from utils import save_json

class BookVibeCollector:
    def __init__(self):
        self.books_data = []
        self.setup_driver()

    def setup_driver(self):
        """Setup Selenium Chrome driver"""
        print("🔧 Setting up browser...")
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        print("✅ Browser ready")

    def close_driver(self):
        """Close the browser"""
        if hasattr(self, 'driver'):
            self.driver.quit()

    def scrape_goodreads_list(self, list_url, max_books=50):
        """Scrape books from a Goodreads list"""
        print(f"📚 Scraping list: {list_url}")

        self.driver.get(list_url)
        time.sleep(3)  # Wait for page to load

        soup = BeautifulSoup(self.driver.page_source, 'html.parser')

        # Try multiple possible structures
        book_rows = soup.find_all('tr', {'itemtype': 'http://schema.org/Book'})
        if not book_rows:
            # Alternative structure
            book_rows = soup.find_all('div', class_=lambda x: x and 'bookTitle' in str(x))

        books = []
        for i, row in enumerate(book_rows[:max_books]):
            try:
                # Get book title and URL
                title_tag = row.find('a', class_=lambda x: x and 'bookTitle' in str(x))
                if not title_tag:
                    title_tag = row.find('a', {'itemprop': 'url'})

                if not title_tag:
                    continue

                title = title_tag.get_text(strip=True)
                book_url = title_tag.get('href', '')

                if not book_url.startswith('http'):
                    book_url = f"https://www.goodreads.com{book_url}"

                # Get author
                author_tag = row.find('a', class_=lambda x: x and 'authorName' in str(x))
                if not author_tag:
                    author_tag = row.find('span', {'itemprop': 'author'})
                    if author_tag:
                        author_tag = author_tag.find('a')

                author = author_tag.get_text(strip=True) if author_tag else "Unknown"

                # Get rating
                rating_tag = row.find('span', class_=lambda x: x and 'minirating' in str(x))
                rating = rating_tag.get_text(strip=True) if rating_tag else "N/A"

                books.append({
                    'title': title,
                    'author': author,
                    'rating': rating,
                    'url': book_url
                })

                print(f"  ✓ Found: {title} by {author}")

            except Exception as e:
                print(f"  ✗ Error parsing book row: {e}")
                continue

        return books

    def scrape_book_details(self, book):
        """Scrape individual book page for reviews and description using Selenium"""
        print(f"  📖 Getting details for: {book['title']}")

        try:
            self.driver.get(book['url'])
            time.sleep(2)  # Wait for page load

            # Try to click "show more" buttons if they exist
            try:
                show_more_buttons = self.driver.find_elements(By.CLASS_NAME, "Button--inline")
                for button in show_more_buttons[:2]:  # Click first couple
                    try:
                        button.click()
                        time.sleep(0.5)
                    except:
                        pass
            except:
                pass

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            # Get description - try multiple selectors
            description = ""

            # Try new structure
            desc_div = soup.find('div', {'data-testid': 'description'})
            if desc_div:
                description = desc_div.get_text(strip=True)

            # Try old structure
            if not description:
                desc_tag = soup.find('div', {'id': 'description'})
                if desc_tag:
                    spans = desc_tag.find_all('span')
                    for span in spans:
                        text = span.get_text(strip=True)
                        if len(text) > len(description):
                            description = text

            # Try even older structure
            if not description:
                desc_tag = soup.find('div', class_=lambda x: x and 'BookPageMetadataSection__description' in str(x))
                if desc_tag:
                    description = desc_tag.get_text(strip=True)

            book['description'] = description
            print(f"    ✓ Got description ({len(description)} chars)")

            # Get reviews - try multiple structures
            reviews = []

            # Try new review structure
            review_elements = soup.find_all('div', class_=lambda x: x and 'ReviewText' in str(x))
            for review_elem in review_elements[:config.REVIEWS_PER_BOOK]:
                review_text = review_elem.get_text(strip=True)
                if review_text and len(review_text) > 50:  # Filter out short/empty reviews
                    reviews.append(review_text)

            # Try old structure if nothing found
            if not reviews:
                review_divs = soup.find_all('div', {'class': 'reviewText'})
                for review_div in review_divs[:config.REVIEWS_PER_BOOK]:
                    spans = review_div.find_all('span')
                    for span in spans:
                        text = span.get_text(strip=True)
                        if len(text) > 50:
                            reviews.append(text)
                            break

            # Try another structure
            if not reviews:
                review_sections = soup.find_all('section', class_=lambda x: x and 'ReviewCard' in str(x))
                for section in review_sections[:config.REVIEWS_PER_BOOK]:
                    text = section.get_text(strip=True)
                    if len(text) > 50:
                        reviews.append(text)

            book['reviews'] = reviews
            print(f"    ✓ Got {len(reviews)} reviews")

        except Exception as e:
            print(f"    ✗ Error scraping book details: {e}")
            book['description'] = ""
            book['reviews'] = []

        return book

    def enrich_with_google_books(self, book):
        """Add Google Books data"""
        print(f"  📗 Enriching with Google Books: {book['title']}")

        try:
            query = f"{book['title']} {book['author']}"
            url = f"https://www.googleapis.com/books/v1/volumes?q={query}&key={config.GOOGLE_BOOKS_API_KEY}"

            response = requests.get(url)
            data = response.json()

            if 'items' in data and len(data['items']) > 0:
                volume_info = data['items'][0]['volumeInfo']

                book['google_description'] = volume_info.get('description', '')
                book['categories'] = volume_info.get('categories', [])
                book['published_date'] = volume_info.get('publishedDate', '')
                book['page_count'] = volume_info.get('pageCount', 0)

                print(f"    ✓ Added Google Books data")
            else:
                print(f"    ✗ No Google Books data found")

        except Exception as e:
            print(f"    ✗ Error fetching Google Books: {e}")

        return book

    def collect_all(self):
        """Main collection process"""
        print("🚀 Starting Book Vibe Collection...\n")

        all_books = []

        try:
            for list_url in config.GOODREADS_LISTS:
                # Get books from list
                books = self.scrape_goodreads_list(list_url, config.BOOKS_PER_LIST)

                # Get details for each book
                for book in books:
                    book = self.scrape_book_details(book)
                    book = self.enrich_with_google_books(book)
                    all_books.append(book)

                print(f"✅ Completed list: {len(books)} books\n")

        finally:
            # Always close the browser
            self.close_driver()

        # Save data
        save_json(all_books, config.OUTPUT_FILE)
        print(f"\n🎉 DONE! Collected {len(all_books)} books total")

        return all_books

if __name__ == "__main__":
    collector = BookVibeCollector()
    collector.collect_all()
