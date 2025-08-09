from modules.scraper import scrape_all_sources
from modules.formatter import generate_daily_report
from modules.utilities import write_to_obsidian, notify_failure
import traceback

def main():
    try:
        data = scrape_all_sources()
        report = generate_daily_report(data)
        write_to_obsidian(report)
    except Exception as e:
        notify_failure(str(e))
        traceback.print_exc()

if __name__ == "__main__":
    main()
