# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python automation tool that collects space weather data from multiple sources (NOAA, UK Met Office), processes it using OpenAI GPT, and generates daily reports for an Obsidian vault. The system runs as a scheduled task and includes email notifications for failures.

## Common Development Commands

### Setup and Dependencies
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file from template
cp .env.example .env
# Then edit .env with your API keys and paths
```

### Running the Application
```bash
# Run the main workflow
python main.py

# Test individual modules
python example_usage.py

# Run in the background (Unix-like systems)
nohup python main.py &
```

### Development and Testing
```bash
# No formal test suite exists yet
# Use example_usage.py to test module functionality

# Check module imports
python -c "from modules.scraper import scrape_all_sources; print('✓ Import successful')"

# Test scraping without running full pipeline
python -c "from modules.scraper import fetch_noaa_discussion; print(fetch_noaa_discussion()[:200])"
```

## Architecture and Key Components

### Module Structure
The codebase follows a modular architecture with clear separation of concerns:

- **main.py**: Orchestrates the entire workflow with error handling and notifications
- **modules/scraper.py**: Contains functions to fetch data from external sources
  - `fetch_noaa_discussion()`: Gets NOAA space weather discussion
  - `fetch_ukmo_forecast()`: Gets UK Met Office forecast
  - `fetch_recent_flares()`: Gets solar flare data
  - `fetch_active_regions()`: Gets active region data
  - `scrape_all_sources()`: Aggregates all data sources
- **modules/formatter.py**: Uses OpenAI API to generate human-readable reports from scraped data
- **modules/utilities.py**: Contains utility functions for:
  - Writing reports to Obsidian vault
  - Sending email notifications on failure
  - Extracting flare information using regex patterns

### Data Flow
1. **Scraping**: Multiple HTTP requests to space weather services
2. **Processing**: Data aggregation and formatting
3. **AI Generation**: OpenAI GPT creates narrative report
4. **Output**: Markdown file saved to Obsidian vault with datetime stamp
5. **Error Handling**: Email notifications via SMTP on any failure

### Key Integration Points
- **OpenAI API**: Used for report generation (requires API key in .env)
- **Obsidian Vault**: Output directory must exist and be writable
- **Email SMTP**: For failure notifications (Gmail SMTP by default)
- **External APIs**: NOAA, UK Met Office, and solar activity feeds (no auth required)

### Environment Variables Required
Critical variables that must be set in .env:
- `OPENAI_API_KEY`: For GPT report generation
- `OBSIDIAN_VAULT_PATH`: Absolute path to output directory
- `EMAIL_*`: SMTP configuration for notifications
- `SCHEDULE_TIME`: When to run daily (24-hour format)

## Detailed Code Flow and Function Documentation

### 1. Entry Point: `main.py`
The main script that orchestrates the entire workflow:

```python
def main():
```
- **Purpose**: Coordinates all operations with top-level error handling
- **Flow**:
  1. Calls `scrape_all_sources()` to gather data
  2. Passes data to `generate_daily_report()` for AI processing
  3. Writes report using `write_to_obsidian()`
  4. If any exception occurs, calls `notify_failure()` with error details
  5. Prints full traceback for debugging

### 2. Data Collection: `modules/scraper.py`

#### Helper Function: `create_session()`
- Creates a requests Session with retry logic
- Configures 3 retries with exponential backoff (0.3s factor)
- Retries on HTTP 500, 502, 504 status codes
- Used by all fetch functions for resilient connections

#### Individual Fetch Functions:
Each follows the same pattern with error handling and 30-second timeout:

**`fetch_noaa_discussion()`**
- URL: https://services.swpc.noaa.gov/text/discussion.txt
- Returns: Plain text discussion of current space weather conditions
- Content: Solar activity summary, forecast, and geomagnetic conditions

**`fetch_ukmo_forecast()`**
- URL: https://weather.metoffice.gov.uk/specialist-forecasts/space-weather
- Returns: HTML page containing UK Met Office space weather forecast
- Content: European perspective on space weather, aurora forecasts

**`fetch_recent_flares()`**
- URL: http://helio.mssl.ucl.ac.uk/helio-vo/solar_activity/current/
- Returns: HTML/text data about recent solar flares
- Content: List of recent flare events with times and classifications

**`fetch_active_regions()`**
- URL: https://services.swpc.noaa.gov/text/srs.txt
- Returns: Solar Region Summary (SRS) text file
- Content: Active region numbers, locations, magnetic configurations

#### Aggregation Function: `scrape_all_sources()`
- **Purpose**: Collects data from all sources into a single dictionary
- **Error Handling**: Each source is wrapped in try-except to prevent one failure from stopping others
- **Returns**: Dictionary with keys:
  - `noaa_discussion`: NOAA text or error message
  - `ukmo_forecast`: UK Met Office HTML or error message
  - `recent_flares`: Flare data or error message
  - `active_regions`: SRS data or error message

### 3. Report Generation: `modules/formatter.py`

**Setup**:
- Loads environment variables using `python-dotenv`
- Initializes OpenAI client with API key from environment
- Uses modern OpenAI API (v1.0+) syntax

**`generate_daily_report(data: dict, model="gpt-4", temperature=0.7)`**
- **Purpose**: Transforms raw scraped data into readable report
- **Parameters**:
  - `data`: Dictionary from `scrape_all_sources()`
  - `model`: OpenAI model to use (default: gpt-4)
  - `temperature`: Creativity parameter (0.7 = balanced)
- **Process**:
  1. Constructs comprehensive prompt with all data sections
  2. Requests report with specific structure:
     - Current conditions
     - Solar activity summary
     - 24-48 hour forecast
     - Potential Earth/technology impacts
  3. Uses system prompt to set expert analyst persona
  4. Returns markdown-formatted report
- **Error Handling**: Catches OpenAI API errors and returns error message

### 4. Utility Functions: `modules/utilities.py`

**Environment Setup**:
- Loads `.env` file on module import
- Makes environment variables available to all functions

**`extract_flare_info(discussion_text)`**
- **Purpose**: Parses text to find and analyze solar flare mentions
- **Process**:
  1. Uses regex pattern `([CMX])([0-9]+\.?[0-9]*)` to find flares
  2. Converts to uppercase for consistency
  3. Assigns numerical values for comparison:
     - X-class: 1000 + magnitude (e.g., X2.5 = 1002.5)
     - M-class: 100 + magnitude (e.g., M5.0 = 105.0)
     - C-class: 10 + magnitude (e.g., C3.2 = 13.2)
  4. Finds highest flare by numerical value
- **Returns**: Tuple of (count, highest_flare_string)
- **Note**: Properly handles magnitude comparison (X1.0 > M9.9 > C9.9)

**`write_to_obsidian(report)`**
- **Purpose**: Saves generated report to Obsidian vault
- **Process**:
  1. Reads `OBSIDIAN_VAULT_PATH` from environment
  2. Creates filename: `space-weather-YYYY-MM-DD.md`
  3. Ensures directory exists (creates if needed)
  4. Writes report with UTF-8 encoding
  5. Prints success message with file path
- **Error Handling**: Raises ValueError if path not configured

**`notify_failure(error_message)`**
- **Purpose**: Sends email alert when script fails
- **Email Configuration** (from environment):
  - `EMAIL_SENDER`: From address
  - `EMAIL_PASSWORD`: SMTP authentication
  - `EMAIL_RECEIVER`: To address
  - `SMTP_SERVER`: Mail server (default: smtp.gmail.com)
  - `SMTP_PORT`: SMTP port (default: 587)
- **Process**:
  1. Checks if email configuration is complete
  2. Creates MIME multipart message
  3. Includes error details and timestamp
  4. Connects via STARTTLS for security
  5. Sends email and confirms delivery
- **Fallback**: If email fails or not configured, prints error to console

### 5. Example Usage: `example_usage.py`
- Simple test script for development
- Demonstrates the two-step process:
  1. Scrape data with visual feedback
  2. Generate report and display result
- Useful for testing without side effects (no file writing/email)

### Error Handling Strategy

1. **Network Errors**: Handled at scraper level with retries and timeouts
2. **API Errors**: Caught in formatter, returns error message
3. **File System Errors**: Caught in utilities, raised to main
4. **Configuration Errors**: Validated before use, clear error messages
5. **Top-Level Catch-All**: Main.py catches any unhandled exceptions

### Security Considerations

- API keys stored in `.env` file (not in code)
- `.env` should be in `.gitignore`
- Email passwords should use app-specific passwords
- HTTPS used for all external APIs
- No sensitive data logged to console