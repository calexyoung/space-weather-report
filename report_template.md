# Space Weather Report Template

## Sun news {DATE}: {HEADLINE}
({TIME_PERIOD} UTC to {TIME_PERIOD} UTC)

### Today's top story:
{PRIMARY_EVENT_DESCRIPTION}. {IMPACT_DETAILS}. {TIMING_AND_EFFECTS}.

### Flare activity: 
{ACTIVITY_LEVEL}, with {FLARE_DETAILS}. The strongest was a {STRONGEST_FLARE} from {REGION_INFO}. {ADDITIONAL_FLARE_INFO}. {M_X_CLASS_STATUS}.

### Sunspots: 
There are {TOTAL_REGIONS} active regions visible, {NUMBERED_COUNT} of them numbered. The largest region is {LARGEST_REGION_DESCRIPTION}. The second-largest region is {SECOND_LARGEST_DESCRIPTION}. {OTHER_REGIONS_SUMMARY}.

### CMEs? 
{CME_OBSERVATIONS}. {EARTH_IMPACT_ASSESSMENT}. {ANTICIPATED_CME_STATUS}.

### Solar wind: 
Speeds were {SPEED_RANGE_1} km/s, then {SPEED_CHANGE_DESCRIPTION} to {SPEED_RANGE_2} km/s later in the day. The IMF {IMF_STRENGTH_DESCRIPTION}, with the crucial Bz component {BZ_BEHAVIOR}. {INTERPLANETARY_ASSESSMENT}.

### Geomagnetic field: 
Conditions were {EARLY_CONDITIONS} early in the day, but shifted to {LATER_CONDITIONS} (Kp = {KP_RANGE}) levels later. {CAUSE_EXPLANATION}.

## What's ahead? Sun–Earth forecast ({FORECAST_DATE_RANGE})

### Flare activity: 
Expected to {FLARE_FORECAST}, with {FLARE_PROBABILITY} (R{RADIO_BLACKOUT_SCALE}). {WATCH_AREAS}.

### Geomagnetic outlook:

**{DATE_1}**: {STORM_LEVEL} ({STORM_DESCRIPTION}) conditions {LIKELIHOOD}, with {ADDITIONAL_POSSIBILITY}, driven by {CAUSE}.

**{DATE_2}**: Conditions should {TREND_DESCRIPTION}, but {PERSISTENCE_NOTE}.

**{DATE_3}–{DATE_4}**: {BASELINE_CONDITIONS}, but {NEW_THREAT} as {NEW_SOURCE}.

### Solar wind: 
Expected to {WIND_TREND} through {DATE_RANGE}. {NEW_STREAM_FORECAST}.

### Energetic particles:

**Electron flux** {ELECTRON_STATUS}, expected to {ELECTRON_FORECAST} through {DATE_RANGE} before {ELECTRON_TREND}.

**{RADIATION_STORM_STATUS}**, and proton levels {PROTON_STATUS}.

{CLOSING_MESSAGE} 🌌📸

## Solar Flares (24-hour period)
*{PREVIOUS_DATE} 11:00 UTC to {CURRENT_DATE} 11:00 UTC*

| Peak Time (UTC) | Size | AR Number | Location |
|-----------------|------|-----------|----------|
{FLARE_TABLE_ROWS}

---

## Template Usage Notes:

### Placeholders to Replace:
- **Dates**: {DATE}, {FORECAST_DATE_RANGE}, individual forecast dates
- **Headlines**: {HEADLINE} - Summarize the main event in 5-10 words
- **Time Periods**: {TIME_PERIOD} - Usually 11 UTC for 24-hour periods
- **Activity Levels**: Use terms like "low", "moderate", "high"
- **Storm Scales**: 
  - Geomagnetic: G1 (Minor), G2 (Moderate), G3 (Strong), G4 (Severe), G5 (Extreme)
  - Radio Blackouts: R1-R2 (Minor-Moderate), R3 (Strong), R4 (Severe), R5 (Extreme)
- **Kp Values**: 0-9 scale (3-4 = unsettled/active, 5 = G1, 6 = G2, etc.)

### Style Guidelines:
- Lead with the most significant event
- Use clear, accessible language while maintaining technical accuracy
- Include specific measurements (speeds, field strengths, flare classes)
- Provide context for impacts on Earth/technology
- End with an engaging call-to-action for aurora watchers when appropriate
- Use emojis sparingly and only at the end

### Content Structure:
1. **Current Conditions** (past 24 hours):
   - Flare activity summary
   - Sunspot analysis
   - CME status
   - Solar wind measurements
   - Geomagnetic field response

2. **Forecast** (next 3-4 days):
   - Expected flare activity
   - Day-by-day geomagnetic outlook
   - Solar wind predictions
   - Particle environment

### Key Elements to Include:
- Specific flare classifications (C, M, X-class)
- Active region numbers (AR####)
- Solar wind speeds in km/s
- IMF strength in nT
- Bz component direction (northward/southward)
- Kp indices
- Storm probabilities and levels

### Flare Table Notes:
- **Time Period**: Always covers previous day 11:00 UTC to current day 11:00 UTC
- **Data Source**: Scraped from HELIO solar activity monitor
- **Table Format**: 
  - Peak Time: HH:MM format
  - Size: Flare classification (e.g., C3.3, M1.5, X2.1)
  - AR Number: Active region number (e.g., 3419) or '-' if unknown
  - Location: Solar coordinates when available
- **Ordering**: Most recent flares first
- **Note**: The flare table is automatically generated from parsed data