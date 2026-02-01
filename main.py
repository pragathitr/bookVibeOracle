# main.py
import sys
import io
from scraper_v2 import BookVibeCollector

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

if __name__ == "__main__":
    print("=" * 60)
    print("BOOK VIBE ORACLE - Data Collection v2")
    print("=" * 60)
    print()

    collector = BookVibeCollector()
    books = collector.collect_all()

    print("\n" + "=" * 60)
    print("Collection complete! Ready for RAG setup.")
    print("=" * 60)
