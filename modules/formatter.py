import os
from openai import OpenAI
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def truncate_text(text, max_chars=4000):
    """Truncate text to a maximum number of characters while preserving completeness."""
    if len(text) <= max_chars:
        return text
    
    # Try to truncate at a sentence boundary
    truncated = text[:max_chars]
    last_period = truncated.rfind('.')
    last_newline = truncated.rfind('\n')
    
    # Use the latest sentence or paragraph boundary
    boundary = max(last_period, last_newline)
    if boundary > max_chars * 0.8:  # Only use if we're keeping at least 80% of the text
        return truncated[:boundary + 1] + "\n[... truncated for length]"
    else:
        return truncated + "\n[... truncated for length]"

def format_flare_table(flares_24hr):
    """Format the 24-hour flare data as a markdown table."""
    if not flares_24hr:
        return "\n## Solar Flare Activity (24-hour window)\n\nNo flares detected in the past 24 hours.\n"
    
    table = "\n## Solar Flare Activity (24-hour window)\n\n"
    table += "| Peak Time (UTC) | Size | AR Number |\n"
    table += "|-----------------|------|------------|\n"
    
    for flare in flares_24hr:
        ar = flare['ar_number'] or '-'
        table += f"| {flare['peak_time']} | {flare['size']} | {ar} |\n"
    
    return table

def generate_daily_report(data: dict, model="gpt-4", temperature=0.4) -> str:
    """Generate a daily space weather report from scraped data."""
    
    # Truncate each data source to prevent token limit issues
    noaa_data = truncate_text(data.get('noaa_discussion', 'No NOAA discussion available'), 2500)
    ukmo_data = truncate_text(data.get('ukmo_forecast', 'No UK Met Office forecast available'), 2000)
    flares_data = truncate_text(data.get('recent_flares', 'No recent flare data available'), 1500)
    regions_data = truncate_text(data.get('active_regions', 'No active region data available'), 1500)
    
    # Get the parsed flare data for the table
    flares_24hr = data.get('flares_24hr', [])
    
    # Get current date
    current_date = datetime.now()
    date_str = current_date.strftime("%B %d")
    
    # Create a comprehensive prompt from the data
    prompt = f"""
    Create a daily space weather report following this EXACT format:
    
    DATA SOURCES:
    
    NOAA DISCUSSION:
    {noaa_data}
    
    UK MET OFFICE FORECAST:
    {ukmo_data}
    
    RECENT SOLAR FLARES:
    {flares_data}
    
    ACTIVE REGIONS:
    {regions_data}
    
    REPORT FORMAT:
    
    <h3>Sun news {date_str}: [Create an attention-grabbing headline based on the most significant space weather development]</he>
    <h4>(11 UTC to 11 UTC)</h4>
    
    <strong>Today's top story:</strong> [Write 2-3 sentences about the most significant current or expected space weather event. Focus on what's most relevant to Earth - whether it's incoming solar wind, geomagnetic storms, solar flares, or aurora possibilities. Include specific timing and expected impacts.]</li>
    
    <ul>
    <li><strong>Flare activity</strong> is <em>[very low/low/moderate/high]</em>. [Provide details about flare counts in the past 24 hours, listing specific flares with their classifications, times (in UTC), and source regions. Example format: "We saw X C-class flares over the past day. The strongest was a [classification] flare from [region] at [time] UTC on [date]."]</li>
    
    <li><strong>There are currently [number] sunspot regions</strong> on the Earth-facing disk. [Describe the most significant active regions, their magnetic configurations (alpha, beta, beta-gamma, beta-gamma-delta), size, and flare potential. Mention specific region numbers like AR####.]</li>
    
    <li><strong>Blasts from the sun?</strong> [Describe any coronal mass ejections (CMEs), filament eruptions, or other solar phenomena. Include timing, location on the solar disk, and Earth-directed analysis. If no significant events, state "No Earth-directed CMEs were observed."]</li>
    
    <li><strong>Solar wind</strong> conditions [describe current conditions - increased/decreased/remained steady], [provide specific values like "ending the period around ### km/s"]. [Describe the interplanetary magnetic field (IMF) strength and Bz orientation]. These are [typical quiet/enhanced/disturbed] solar wind conditions.</li>
    
    <li><strong>Earth's magnetic field</strong> has been [quiet/unsettled/active/stormy] (Kp = [range]). [Add context about any geomagnetic activity and its cause]. As of this writing, the Kp index is at [current value].</li>
    </ul>
    
    <h3>What's ahead? Sun-Earth forecast</h3>
    
    <ul>
    <li></strong>[Flare activity forecast]</strong>: The chance for M (moderate) flares is [X]% today, and the chance for X (strong) flares is [Y]% today.</li>
    
    <li><strong>Geomagnetic activity forecast:</strong> [Provide detailed 3-day forecast including expected conditions (quiet/unsettled/active/storm levels), timing of any enhancements, and specific causes like coronal hole high-speed streams (CH HSS) or CME arrivals. Use specific G-scale levels when storms are expected.]</li>
    </ul>

    CRITICAL INSTRUCTIONS:
    1. Write in a conversational, engaging style similar to a news report
    2. Use specific numbers, times, and measurements from the data
    3. Focus on Earth-relevant impacts (auroras, storms, technology effects)
    4. Include region numbers (AR####) for active regions
    5. Use proper space weather terminology (CIR, CH HSS, CME, IMF, Bz)
    6. Mention specific timing for expected events
    7. Keep paragraphs flowing naturally without bullet points or headers
    8. Make the top story compelling and relevant to readers
    """
    
    try:
        # Try with GPT-4 first
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are an expert space weather forecaster writing engaging daily reports for a general audience interested in space weather. You combine technical accuracy with accessible explanations, focusing on Earth-relevant impacts like auroras, geomagnetic storms, and technology effects. You understand NOAA space weather scales (G for geomagnetic storms, R for radio blackouts, S for solar radiation storms) and solar phenomena (CMEs, coronal holes, solar wind). Write in a conversational news style while maintaining scientific accuracy."},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=3000  # Increased for detailed report format
        )
        report_content = response.choices[0].message.content.strip()
        
        # Append the flare table to the report
        flare_table = format_flare_table(flares_24hr)
        return report_content + "\n\n" + flare_table
    except Exception as e:
        if "rate_limit_exceeded" in str(e) or "tokens" in str(e):
            # If token limit exceeded, try with GPT-3.5-turbo as fallback
            try:
                print("Token limit exceeded with GPT-4, falling back to GPT-3.5-turbo...")
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are an expert space weather forecaster writing engaging daily reports for a general audience interested in space weather. You combine technical accuracy with accessible explanations, focusing on Earth-relevant impacts like auroras, geomagnetic storms, and technology effects. You understand NOAA space weather scales (G for geomagnetic storms, R for radio blackouts, S for solar radiation storms) and solar phenomena (CMEs, coronal holes, solar wind). Write in a conversational news style while maintaining scientific accuracy."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=temperature,
                    max_tokens=3000
                )
                report_content = response.choices[0].message.content.strip()
                
                # Append the flare table to the report
                flare_table = format_flare_table(flares_24hr)
                return report_content + "\n\n" + flare_table
            except Exception as fallback_e:
                return f"Error during LLM generation (both GPT-4 and GPT-3.5): {fallback_e}"
        else:
            return f"Error during LLM generation: {e}"
