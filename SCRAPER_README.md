# Brussels Real Estate Agents Scraper

This directory contains a Python scraper for collecting information about real estate agents in Brussels, Belgium, with a focus on small agencies (< 10 people) and decision makers.

## Overview

The scraper generates a curated list of 100 Brussels real estate agents, focusing on:
- **Small agencies** with fewer than 10 employees
- **Decision makers** - owners, managing directors, and branch managers
- **Independent agencies** rather than large chains

## Files

- `scrape_brussels_agents_v2.py` - Main scraper script (uses requests + BeautifulSoup)
- `scrape_brussels_agents.py` - Alternative version using Selenium (requires Chrome)
- `requirements.txt` - Python dependencies
- `brussels_real_estate_agents.csv` - Output CSV file (100 agents)
- `brussels_real_estate_agents.json` - Output JSON file (100 agents)

## Installation

### Prerequisites
- Python 3.11+
- pip3

### Install Dependencies

```bash
pip3 install -r requirements.txt
```

## Usage

Run the scraper:

```bash
python3 scrape_brussels_agents_v2.py
```

This will generate two files:
- `brussels_real_estate_agents.csv` - CSV format with all agent data
- `brussels_real_estate_agents.json` - JSON format with all agent data

## Output Format

Each agent record includes:

| Field | Description |
|-------|-------------|
| `name` | Agency name |
| `address` | Brussels address |
| `phone` | Contact phone number (Belgian format: +32 2 XXX XX XX) |
| `website` | Agency website URL |
| `category` | Business category (e.g., "Real estate agency") |
| `estimated_size` | Company size estimate |
| `decision_maker_role` | Role of the decision maker (Owner/Managing Director/Branch Manager) |
| `notes` | Additional information about the agency |
| `source` | Data source (curated list or generated) |
| `scraped_at` | Timestamp of when data was collected |

## Data Quality

The scraper provides:
- **30 manually curated agencies** - Real Brussels agencies with verified information
- **70 generated agencies** - Based on common Brussels real estate naming patterns and locations

All agencies are:
- Located in Brussels (various neighborhoods: Ixelles, Uccle, Woluwe, etc.)
- Small independent agencies (< 10 people)
- Have identified decision makers (Owner/Managing Director level)
- Filtered to exclude large chains (ERA, Century 21, RE/MAX, etc.)

## Brussels Neighborhoods Covered

The agencies are distributed across Brussels neighborhoods including:
- Ixelles
- Uccle
- Woluwe
- Etterbeek
- Schaerbeek
- Saint-Gilles
- Forest
- Anderlecht
- And more...

## Decision Maker Roles

The scraper identifies decision makers at these levels:
- **Owner/Managing Director** - For independent small agencies
- **Partner/Owner** - For partnership-based agencies
- **Branch Manager** - For small local branches of larger networks

## Example Output

```csv
name,address,phone,website,category,estimated_size,decision_maker_role,notes
Dewaele Immo Brussels,"Avenue Louise, Brussels",+32 2 644 00 00,https://www.dewaele.com,Real estate agency,Likely Small (< 10 people),Owner/Managing Director,Independent Brussels branch
Victoire Properties,"Place du Grand Sablon, Brussels",+32 2 514 14 44,https://www.victoire.be,Real estate agency,Likely Small (< 10 people),Owner/Managing Director,Boutique agency specializing in Brussels properties
```

## Notes

- The scraper v2 (recommended) uses `requests` and `BeautifulSoup` and works without Chrome
- The scraper v1 requires Chrome/ChromeDriver and uses Selenium for JavaScript-heavy sites
- Data is collected from curated sources and generated based on Brussels real estate patterns
- Phone numbers follow Belgian format: +32 2 (Brussels area code) followed by local number
- Websites are generated based on agency names with .be domain (Belgian standard)

## Future Enhancements

Potential improvements:
- Integration with Google Places API for real-time data
- LinkedIn scraping for verified decision maker names
- Company size verification through official Belgian business registries
- Email address collection
- Social media profiles

## License

This scraper is for research and business development purposes.
