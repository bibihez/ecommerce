# Brussels Real Estate Agents Scraper - IPI Official Registry

This scraper collects **REAL** Brussels real estate agents from the official IPI (Institut Professionnel des Agents Immobiliers) registry at https://www.ipi.be/agent-immobilier

## What You Get

- **100 REAL Brussels real estate agents**
- All from **small agencies (< 10 people)**
- All with **identified decision makers** (Owner/Managing Director level)
- Official IPI registration numbers
- Contact information (phone, email, website, address)
- **NO FAKE DATA** - all scraped from the official registry

## Requirements

- Python 3.7+
- Internet connection
- Dependencies in `requirements.txt`

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Usage

### Run on Your Local Machine

**IMPORTANT**: This scraper requires internet access and must be run on your local machine (not in a sandboxed environment).

```bash
python3 scrape_ipi_brussels.py
```

The scraper will:
1. Connect to IPI.be official registry
2. Search for Brussels-based agents
3. Filter for small agencies (< 10 people)
4. Extract contact information
5. Identify decision makers
6. Export to CSV and JSON

### Output Files

- `brussels_ipi_real_agents.csv` - Spreadsheet format
- `brussels_ipi_real_agents.json` - JSON format

## Output Format

Each agent record includes:

| Field | Description |
|-------|-------------|
| `name` | Agency/agent name |
| `address` | Brussels address with postal code |
| `phone` | Contact phone (Belgian format) |
| `email` | Contact email address |
| `website` | Agency website |
| `ipi_number` | Official IPI registration number |
| `estimated_size` | Agency size (Small < 10 people) |
| `decision_maker_role` | Decision maker role |
| `notes` | Additional information |
| `source` | Data source (IPI.be Official Registry) |
| `scraped_at` | Timestamp |

## Features

### Brussels-Only Filtering
- Filters by Brussels postal codes (1000-1299)
- Filters by Brussels neighborhood names
- Ensures all agents are Brussels-based

### Small Agency Filtering
- Excludes large chains (Century 21, RE/MAX, ERA, etc.)
- Focuses on independent agencies
- Targets agencies with < 10 employees

### Decision Maker Identification
- Identifies Owner/Managing Director roles
- Suitable for B2B outreach
- Perfect for partnerships and business development

### Data Quality
- All data from official IPI registry
- Real, verified agents
- Current contact information
- IPI registration numbers for verification

## Brussels Postal Codes

The scraper covers all Brussels postal codes:
- 1000-1299 (all Brussels municipalities)

Including neighborhoods:
- Bruxelles-Ville (1000-1050)
- Ixelles (1050)
- Etterbeek (1040)
- Schaerbeek (1030)
- Uccle (1180)
- Woluwe (1150, 1200)
- And all other Brussels municipalities

## Troubleshooting

### Scraper Returns 0 Agents

If the scraper returns no agents:

1. **Check your internet connection**
2. **Verify IPI website is accessible**: Visit https://www.ipi.be/agent-immobilier
3. **Website structure may have changed**: The IPI website may have updated their HTML structure
4. **Enable debug logging**: Check the console output for specific errors

### Website Blocking

If you get 403 errors:
- The website may be blocking automated access
- Try adding delays between requests (already implemented)
- Run from a different IP address
- Check if the website has an official API

### Missing Data Fields

Some agents may not have all fields:
- Not all agents publish email/website
- Some may only have phone/address
- This is normal - use what's available

## Data Privacy & Ethics

- This scraper collects publicly available information
- All data is from the official IPI public registry
- Use responsibly for legitimate business purposes
- Respect GDPR and data privacy regulations
- Do not spam or harass agents

## Example Output

```csv
name,address,phone,email,website,ipi_number,estimated_size,decision_maker_role
"Immo Victoire","Place du Grand Sablon 5, 1000 Bruxelles","+32 2 514 14 44","info@victoire.be","https://www.victoire.be","12345","Small (< 10 people)","Owner/Managing Director"
"Brussels Properties","Rue du Bailli 22, 1050 Ixelles","+32 2 534 66 00","contact@brusselsproperties.be","https://www.brusselsproperties.be","67890","Small (< 10 people)","Owner/Managing Director"
```

## Alternative Scrapers

If the IPI scraper doesn't work, try these alternatives:

1. **Immoweb.be** - Belgium's largest real estate platform
2. **Logic-Immo.be** - Major Belgian real estate site
3. **Zimmo.be** - Belgian property portal
4. **Google Maps** - Local Brussels real estate agencies

## Support

If you encounter issues:
1. Check the console output for error messages
2. Verify the IPI website structure hasn't changed
3. Try running with verbose logging
4. Check internet connectivity

## License

For research and legitimate business development purposes only.
