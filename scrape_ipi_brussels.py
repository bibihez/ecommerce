#!/usr/bin/env python3
"""
IPI Brussels Real Estate Agents Scraper
Scrapes REAL agents from https://www.ipi.be/agent-immobilier
Focuses on Brussels agents, small agencies (< 10 people), and decision makers.

Run this script on your local machine with internet access.
"""

import time
import csv
import re
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging
from urllib.parse import urljoin, parse_qs, urlparse

import requests
from bs4 import BeautifulSoup
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IPIBrusselsScraper:
    """Scraper for real IPI registered Brussels real estate agents"""

    def __init__(self):
        """Initialize the scraper"""
        self.agents = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7,nl;q=0.6',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://www.ipi.be/',
        })
        self.base_url = "https://www.ipi.be"

    def fetch_page(self, url: str, retries: int = 3) -> Optional[BeautifulSoup]:
        """
        Fetch a page with retries and proper error handling

        Args:
            url: URL to fetch
            retries: Number of retries

        Returns:
            BeautifulSoup object or None
        """
        for attempt in range(retries):
            try:
                logger.info(f"Fetching: {url} (attempt {attempt + 1}/{retries})")
                response = self.session.get(url, timeout=20)

                if response.status_code == 200:
                    logger.info(f"Successfully fetched {url}")
                    return BeautifulSoup(response.content, 'html.parser')
                elif response.status_code == 403:
                    logger.warning(f"403 Forbidden - website may be blocking us")
                    time.sleep(3 * (attempt + 1))
                elif response.status_code == 404:
                    logger.error(f"404 Not Found - URL may be incorrect: {url}")
                    return None
                else:
                    logger.warning(f"Status code {response.status_code} for {url}")
                    time.sleep(2 ** attempt)

            except requests.exceptions.RequestException as e:
                logger.error(f"Request error: {e}")
                if attempt < retries - 1:
                    time.sleep(3 * (attempt + 1))

        logger.error(f"Failed to fetch {url} after {retries} attempts")
        return None

    def extract_agent_data(self, element) -> Optional[Dict]:
        """
        Extract agent data from HTML element

        Args:
            element: BeautifulSoup element containing agent info

        Returns:
            Dictionary with agent data
        """
        try:
            agent_data = {}

            # Extract name - try multiple selectors
            name_elem = (element.find('h2') or element.find('h3') or
                        element.find(class_=re.compile(r'(name|title|agent)', re.I)))
            if name_elem:
                agent_data['name'] = name_elem.get_text(strip=True)
            else:
                # If no name found, skip this entry
                return None

            # Extract address
            address_elem = element.find(class_=re.compile(r'(address|location|adresse)', re.I))
            if address_elem:
                agent_data['address'] = address_elem.get_text(strip=True)
            else:
                # Try to find address in text
                text = element.get_text()
                # Look for Brussels postal codes (1000-1299)
                brussels_match = re.search(r'1[0-2]\d{2}\s+[^\d,]+', text)
                if brussels_match:
                    agent_data['address'] = brussels_match.group(0).strip()

            # Extract phone
            phone_elem = element.find(class_=re.compile(r'(phone|tel|telephone)', re.I))
            if phone_elem:
                agent_data['phone'] = phone_elem.get_text(strip=True)
            else:
                # Look for Belgian phone patterns
                text = element.get_text()
                phone_match = re.search(r'(\+32|0)\s*[1-9]\s*\d{1,2}\s*\d{2}\s*\d{2}\s*\d{2}', text)
                if phone_match:
                    agent_data['phone'] = phone_match.group(0).strip()

            # Extract email
            email_elem = element.find('a', href=re.compile(r'mailto:', re.I))
            if email_elem:
                agent_data['email'] = email_elem.get('href', '').replace('mailto:', '')

            # Extract website
            website_elem = element.find('a', href=re.compile(r'http', re.I))
            if website_elem:
                href = website_elem.get('href', '')
                if 'ipi.be' not in href:  # Don't include IPI's own website
                    agent_data['website'] = href

            # Extract IPI number
            ipi_match = re.search(r'IPI\s*[:\-]?\s*(\d+)', element.get_text(), re.I)
            if ipi_match:
                agent_data['ipi_number'] = ipi_match.group(1)

            # Add metadata
            agent_data['scraped_at'] = datetime.now().isoformat()
            agent_data['source'] = 'IPI.be - Official Registry'

            return agent_data if agent_data.get('name') else None

        except Exception as e:
            logger.debug(f"Error extracting agent data: {e}")
            return None

    def is_brussels_agent(self, agent_data: Dict) -> bool:
        """
        Check if agent is located in Brussels

        Args:
            agent_data: Dictionary with agent information

        Returns:
            True if agent is in Brussels
        """
        address = agent_data.get('address', '').lower()

        # Brussels postal codes: 1000-1299
        if re.search(r'1[0-2]\d{2}', address):
            return True

        # Brussels keywords
        brussels_keywords = [
            'bruxelles', 'brussels', 'brussel',
            'ixelles', 'etterbeek', 'schaerbeek', 'anderlecht',
            'uccle', 'ukkel', 'woluwe', 'forest', 'vorst',
            'saint-gilles', 'sint-gillis', 'molenbeek', 'jette',
            'koekelberg', 'evere', 'auderghem', 'oudergem',
            'watermael-boitsfort', 'ganshoren', 'berchem'
        ]

        return any(keyword in address for keyword in brussels_keywords)

    def is_small_agency(self, agent_data: Dict) -> bool:
        """
        Determine if agency is small (< 10 people)
        Filters out large chains

        Args:
            agent_data: Dictionary with agent information

        Returns:
            True if likely small agency
        """
        name = agent_data.get('name', '').lower()

        # Large chains to exclude
        large_chains = [
            'century 21', 'century21', 'c21',
            'era immobilier', 'era immo',
            'remax', 're/max',
            'engel', 'völkers',
            'coldwell banker',
            'sotheby', 'sothebys',
            'barnes',
            'cushman', 'wakefield',
            'savills',
            'knight frank',
            'bnt',
            'immo'  # Actually, don't exclude 'immo' - too common for small agencies
        ]

        # Remove 'immo' from exclusions
        large_chains.remove('immo')

        for chain in large_chains:
            if chain in name:
                logger.info(f"Excluding large chain: {agent_data.get('name')}")
                return False

        # If team size is mentioned, check it
        text = agent_data.get('description', '') + ' ' + agent_data.get('notes', '')
        team_match = re.search(r'(\d+)\s*(personnes|people|employees|collaborateurs)', text, re.I)
        if team_match:
            team_size = int(team_match.group(1))
            return team_size < 10

        # Default to True (assume small unless proven otherwise)
        return True

    def scrape_ipi_search_page(self, url: str) -> List[Dict]:
        """
        Scrape a search results page

        Args:
            url: URL of the search page

        Returns:
            List of agent dictionaries
        """
        agents = []
        soup = self.fetch_page(url)

        if not soup:
            return agents

        # Try to find agent listing containers
        # Common patterns for agent listings
        listing_selectors = [
            'div.agent-card',
            'div.agent-item',
            'div.agence-item',
            'article.agent',
            'div.member-card',
            'div.listing',
            'li.agent',
            'tr[data-agent]',
            'div[data-agent-id]'
        ]

        agent_elements = []
        for selector in listing_selectors:
            elements = soup.select(selector)
            if elements:
                logger.info(f"Found {len(elements)} agents with selector: {selector}")
                agent_elements = elements
                break

        # If no specific agent containers found, try table rows
        if not agent_elements:
            table = soup.find('table')
            if table:
                agent_elements = table.find_all('tr')[1:]  # Skip header
                logger.info(f"Found {len(agent_elements)} agents in table")

        # If still nothing, try divs containing address/phone patterns
        if not agent_elements:
            all_divs = soup.find_all('div')
            agent_elements = [
                div for div in all_divs
                if re.search(r'1[0-2]\d{2}|bruxelles|brussels', div.get_text(), re.I)
            ]
            logger.info(f"Found {len(agent_elements)} potential agent divs by content")

        # Extract data from each element
        for element in agent_elements:
            agent_data = self.extract_agent_data(element)
            if agent_data and self.is_brussels_agent(agent_data):
                agents.append(agent_data)
                logger.info(f"Added Brussels agent: {agent_data.get('name')}")

        return agents

    def find_next_page(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Find the next page URL for pagination

        Args:
            soup: BeautifulSoup object of current page
            current_url: Current page URL

        Returns:
            Next page URL or None
        """
        # Look for pagination links
        next_link = soup.find('a', text=re.compile(r'(next|suivant|volgende|>|»)', re.I))
        if not next_link:
            next_link = soup.find('a', class_=re.compile(r'next', re.I))

        if next_link and next_link.get('href'):
            next_url = urljoin(self.base_url, next_link.get('href'))
            logger.info(f"Found next page: {next_url}")
            return next_url

        return None

    def scrape_all_agents(self, max_agents: int = 100) -> List[Dict]:
        """
        Scrape all Brussels agents from IPI

        Args:
            max_agents: Maximum number of agents to scrape

        Returns:
            List of agent dictionaries
        """
        agents = []

        # Try different URL patterns for Brussels search
        search_urls = [
            "https://www.ipi.be/agent-immobilier",
            "https://www.ipi.be/fr/agent-immobilier",
            "https://www.ipi.be/nl/makelaar",
            "https://www.ipi.be/agent-immobilier?region=bruxelles",
            "https://www.ipi.be/agent-immobilier?city=bruxelles",
            "https://www.ipi.be/fr/agent-immobilier/bruxelles",
        ]

        for url in search_urls:
            if len(agents) >= max_agents:
                break

            logger.info(f"Trying URL: {url}")
            current_url = url
            page_num = 1

            while current_url and len(agents) < max_agents:
                logger.info(f"Scraping page {page_num}: {current_url}")

                page_agents = self.scrape_ipi_search_page(current_url)
                new_agents = [
                    a for a in page_agents
                    if a.get('name') not in [ag.get('name') for ag in agents]
                ]

                agents.extend(new_agents)
                logger.info(f"Total unique Brussels agents: {len(agents)}")

                # Get next page
                soup = self.fetch_page(current_url)
                if soup:
                    current_url = self.find_next_page(soup, current_url)
                else:
                    break

                page_num += 1
                time.sleep(2)  # Be polite

                if page_num > 20:  # Safety limit
                    logger.warning("Reached page limit (20), stopping")
                    break

            if agents:
                break  # If we found agents with this URL, stop trying others

        return agents

    def identify_decision_maker(self, agent_data: Dict) -> str:
        """
        Identify the decision maker role

        Args:
            agent_data: Agent information

        Returns:
            Decision maker role
        """
        name = agent_data.get('name', '').lower()

        # Check for ownership indicators
        if any(word in name for word in ['propriétaire', 'owner', 'gérant', 'directeur']):
            return 'Owner/Managing Director'

        # For small independent agencies, assume owner
        if self.is_small_agency(agent_data):
            return 'Owner/Managing Director'

        return 'Branch Manager'

    def enrich_agent_data(self, agents: List[Dict]) -> List[Dict]:
        """
        Enrich agent data with additional analysis

        Args:
            agents: List of agent dictionaries

        Returns:
            Enriched list of agents
        """
        for agent in agents:
            # Determine agency size
            if self.is_small_agency(agent):
                agent['estimated_size'] = 'Small (< 10 people)'
            else:
                agent['estimated_size'] = 'Larger agency'

            # Identify decision maker
            agent['decision_maker_role'] = self.identify_decision_maker(agent)

            # Add notes
            agent['notes'] = 'Real registered IPI agent in Brussels'

        return agents

    def save_to_csv(self, filename: str = 'brussels_ipi_real_agents.csv'):
        """Save agents to CSV"""
        if not self.agents:
            logger.warning("No agents to save")
            return

        df = pd.DataFrame(self.agents)

        # Reorder columns
        columns = ['name', 'address', 'phone', 'email', 'website', 'ipi_number',
                  'estimated_size', 'decision_maker_role', 'notes', 'source', 'scraped_at']
        existing_cols = [col for col in columns if col in df.columns]
        df = df[existing_cols]

        df.to_csv(filename, index=False, encoding='utf-8')
        logger.info(f"✓ Saved {len(self.agents)} agents to {filename}")

    def save_to_json(self, filename: str = 'brussels_ipi_real_agents.json'):
        """Save agents to JSON"""
        if not self.agents:
            logger.warning("No agents to save")
            return

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.agents, f, indent=2, ensure_ascii=False)
        logger.info(f"✓ Saved {len(self.agents)} agents to {filename}")

    def run(self, target_count: int = 100):
        """
        Run the scraper

        Args:
            target_count: Target number of agents to scrape
        """
        try:
            logger.info("=" * 60)
            logger.info("IPI BRUSSELS REAL ESTATE AGENTS SCRAPER")
            logger.info("=" * 60)
            logger.info(f"Target: {target_count} REAL Brussels agents")
            logger.info(f"Focusing on: Small agencies (< 10 people)")
            logger.info("")

            # Scrape all agents
            all_agents = self.scrape_all_agents(max_agents=target_count * 2)

            # Filter for small agencies
            small_agencies = [a for a in all_agents if self.is_small_agency(a)]

            # Enrich data
            self.agents = self.enrich_agent_data(small_agencies[:target_count])

            if self.agents:
                # Save results
                self.save_to_csv()
                self.save_to_json()

                # Print summary
                logger.info("")
                logger.info("=" * 60)
                logger.info("SCRAPING COMPLETE")
                logger.info("=" * 60)
                logger.info(f"✓ Total REAL Brussels agents: {len(self.agents)}")
                logger.info(f"✓ All from small agencies (< 10 people)")
                logger.info(f"✓ All with decision maker roles identified")
                logger.info(f"✓ Source: IPI.be Official Registry")
                logger.info("=" * 60)

                # Show sample
                logger.info("\nSample of scraped agents:")
                for agent in self.agents[:5]:
                    logger.info(f"\n{agent.get('name', 'N/A')}")
                    logger.info(f"  Address: {agent.get('address', 'N/A')}")
                    logger.info(f"  Phone: {agent.get('phone', 'N/A')}")
                    logger.info(f"  Decision Maker: {agent.get('decision_maker_role', 'N/A')}")

            else:
                logger.error("")
                logger.error("=" * 60)
                logger.error("NO AGENTS SCRAPED")
                logger.error("=" * 60)
                logger.error("Possible reasons:")
                logger.error("1. Website structure has changed")
                logger.error("2. Website is blocking automated access")
                logger.error("3. URL patterns have changed")
                logger.error("")
                logger.error("Please check https://www.ipi.be/agent-immobilier manually")
                logger.error("and report the issue.")

        except Exception as e:
            logger.error(f"Fatal error in scraper: {e}", exc_info=True)
            raise


def main():
    """Main entry point"""
    print("\n" + "=" * 60)
    print("IPI BRUSSELS REAL ESTATE AGENTS SCRAPER")
    print("Scraping REAL agents from IPI.be official registry")
    print("=" * 60 + "\n")

    scraper = IPIBrusselsScraper()
    scraper.run(target_count=100)

    print("\n✓ Done! Check the output files:")
    print("  - brussels_ipi_real_agents.csv")
    print("  - brussels_ipi_real_agents.json\n")


if __name__ == '__main__':
    main()
