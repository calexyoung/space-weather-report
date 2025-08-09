# Example usage of individual modules for testing and development
from modules.scraper import scrape_all_sources
from modules.formatter import generate_daily_report

data = scrape_all_sources()
print("[✓] Scraped data:")
print(data)

report = generate_daily_report(data)
print("\n[✓] Generated Daily Report:")
print(report)
