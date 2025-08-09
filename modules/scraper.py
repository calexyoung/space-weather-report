import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import re
from datetime import datetime, timedelta, timezone

# Create a session with retry logic
def create_session():
    session = requests.Session()
    retry = Retry(
        total=3,
        read=3,
        connect=3,
        backoff_factor=0.3,
        status_forcelist=(500, 502, 504)
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def fetch_noaa_discussion():
    url = "https://services.swpc.noaa.gov/text/discussion.txt"
    session = create_session()
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch NOAA discussion: {str(e)}")

def fetch_ukmo_forecast():
    url = "https://weather.metoffice.gov.uk/specialist-forecasts/space-weather"
    session = create_session()
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch UK Met Office forecast: {str(e)}")

def fetch_recent_flares():
    url = "http://helio.mssl.ucl.ac.uk/helio-vo/solar_activity/current/"
    session = create_session()
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch recent flares: {str(e)}")

def parse_flare_data(html_content):
    """Parse flare data from HELIO HTML content.
    
    Returns a list of dictionaries with keys:
    - peak_time: datetime string in format 'YYYY/MM/DD HH:MM'
    - size: flare classification (e.g., 'C3.4', 'M1.5', 'X2.0')
    - ar_number: active region number (e.g., '14160') or None if '-'
    - location: location coordinates if available (e.g., 'N15W45') or None
    """
    flare_data = []
    
    # The HTML structure has unclosed <tr> tags, so we need a different approach
    # Split by <tr align=center> to get individual rows
    parts = html_content.split('<tr align=center>')
    
    for part in parts[1:]:  # Skip first part which is before the first row
        # Extract cells up to the next <tr or </table>
        # Find the content before the next row starts
        row_end = part.find('<tr')
        if row_end == -1:
            row_end = part.find('</table>')
        if row_end == -1:
            row_end = len(part)
        
        row_content = part[:row_end]
        
        # Extract cells from this row content
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row_content, re.DOTALL)
        
        if len(cells) >= 3:
            # First cell should contain the time link
            time_match = re.search(r'(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2})', cells[0])
            # Second cell should contain the flare size
            size_match = re.search(r'([CMX]\d+\.\d+)', cells[1])
            
            if time_match and size_match:
                peak_time = time_match.group(1)
                size = size_match.group(1)
                
                # Third cell contains AR number (might be in a link or just text)
                ar_number = None
                ar_text = cells[2].strip()
                if ar_text != '-':
                    # Look specifically for region= in links or standalone 4-5 digit numbers
                    # that are likely AR numbers (14xxx range)
                    ar_match = re.search(r'region=(\d{4,5})', ar_text)
                    if not ar_match:
                        # Look for standalone AR numbers in the 14xxx or similar range
                        ar_match = re.search(r'\b(1[0-9]{4}|[2-9]\d{3})\b', ar_text)
                    if ar_match:
                        ar_number = ar_match.group(1)
                
                flare_data.append({
                    'peak_time': peak_time.strip(),
                    'size': size.strip(),
                    'ar_number': ar_number,
                    'location': None  # Location data not available in this table
                })
    
    return flare_data

def filter_flares_by_utc_window(flare_data, reference_time=None):
    """Filter flares within the 24-hour UTC window.
    
    The window is from previous day 11:00 UTC to current day 11:00 UTC.
    
    Args:
        flare_data: List of flare dictionaries from parse_flare_data()
        reference_time: datetime object for the current day (default: now)
    
    Returns:
        List of flares within the 24-hour window
    """
    if reference_time is None:
        reference_time = datetime.now(timezone.utc)
    
    # Calculate window boundaries
    # Current day at 11:00 UTC
    end_time = reference_time.replace(hour=11, minute=0, second=0, microsecond=0)
    if reference_time.hour < 11:
        # If it's before 11:00 UTC, use previous day's window
        end_time = end_time - timedelta(days=1)
    
    # Previous day at 11:00 UTC
    start_time = end_time - timedelta(days=1)
    
    filtered_flares = []
    
    for flare in flare_data:
        # Parse the flare time
        try:
            flare_time = datetime.strptime(flare['peak_time'], '%Y/%m/%d %H:%M')
            # Assume times are in UTC
            flare_time = flare_time.replace(tzinfo=timezone.utc)
            
            if start_time <= flare_time < end_time:
                filtered_flares.append(flare)
        except ValueError:
            # Skip flares with unparseable times
            continue
    
    # Sort by time (most recent first)
    filtered_flares.sort(key=lambda x: x['peak_time'], reverse=True)
    
    return filtered_flares

def fetch_active_regions():
    url = "https://services.swpc.noaa.gov/text/srs.txt"
    session = create_session()
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch active regions: {str(e)}")

def scrape_all_sources():
    """Scrape all space weather data sources and return as a dictionary."""
    data = {}
    
    try:
        data['noaa_discussion'] = fetch_noaa_discussion()
    except Exception as e:
        data['noaa_discussion'] = f"Error fetching NOAA discussion: {str(e)}"
    
    try:
        data['ukmo_forecast'] = fetch_ukmo_forecast()
    except Exception as e:
        data['ukmo_forecast'] = f"Error fetching UK Met Office forecast: {str(e)}"
    
    try:
        # Fetch and parse flare data
        flare_html = fetch_recent_flares()
        data['recent_flares'] = flare_html
        
        # Parse the flare data
        parsed_flares = parse_flare_data(flare_html)
        data['parsed_flares'] = parsed_flares
        
        # Filter for 24-hour window
        data['flares_24hr'] = filter_flares_by_utc_window(parsed_flares)
        
    except Exception as e:
        data['recent_flares'] = f"Error fetching recent flares: {str(e)}"
        data['parsed_flares'] = []
        data['flares_24hr'] = []
    
    try:
        data['active_regions'] = fetch_active_regions()
    except Exception as e:
        data['active_regions'] = f"Error fetching active regions: {str(e)}"
    
    return data
