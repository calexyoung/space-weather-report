# Space Weather Daily Reporter

This project automates the collection, processing, and summarization of daily space weather data using scraped reports from NOAA, Met Office, and solar activity feeds. It uses OpenAI to generate human-readable summaries and stores them in an Obsidian vault.

## Features

- Live web scraping of NOAA & UK Met Office forecasts
- Parsing of flare tables and region magnetic complexity
- GPT-generated daily space weather reports
- Output to Obsidian markdown
- Email failure notifications

## Setup

1. Clone this repo and create a `.env` file (see `.env.example`)
2. Install dependencies: `pip install -r requirements.txt`
3. Set up a CRON job or run `main.py` daily

## Structure

- `main.py` — Entrypoint for the workflow
- `modules/` — Contains all logic for scraping, parsing, GPT, and file output
- `example_usage.py` — Test and inspect modules
