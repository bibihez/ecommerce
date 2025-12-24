#!/usr/bin/env python3
"""
Brussels Real Estate Agents Scraper
Scrapes real estate agents in Brussels, focusing on small agencies (< 10 people)
and decision makers.
"""

import time
import csv
import re
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BrusselsRealEstateAgentScraper:
    """Scraper for Brussels real estate agents"""

    def __init__(self):
        """Initialize the scraper with Chrome driver"""
        self.agents = []
        self.driver = None
        self.setup_driver()

    def setup_driver(self):
        """Setup Chrome driver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Chrome driver initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            raise

    def scrape_google_maps(self, query: str, max_results: int = 100) -> List[Dict]:
        """
        Scrape real estate agents from Google Maps

        Args:
            query: Search query
            max_results: Maximum number of results to scrape

        Returns:
            List of agent dictionaries
        """
        agents = []

        try:
            # Search on Google Maps
            search_url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
            logger.info(f"Searching Google Maps: {search_url}")
            self.driver.get(search_url)

            # Wait for results to load
            time.sleep(5)

            # Scroll to load more results
            results_panel = self.driver.find_element(By.CSS_SELECTOR, '[role="feed"]')

            last_height = 0
            scroll_attempts = 0
            max_scroll_attempts = 50

            while len(agents) < max_results and scroll_attempts < max_scroll_attempts:
                # Find all business listings
                listings = self.driver.find_elements(By.CSS_SELECTOR, 'div[role="article"]')

                logger.info(f"Found {len(listings)} listings, extracted {len(agents)} agents so far")

                # Extract data from new listings
                for listing in listings[len(agents):]:
                    try:
                        agent_data = self.extract_agent_from_listing(listing)
                        if agent_data and self.is_small_agency(agent_data):
                            agents.append(agent_data)
                            logger.info(f"Added: {agent_data.get('name', 'Unknown')}")

                            if len(agents) >= max_results:
                                break
                    except Exception as e:
                        logger.debug(f"Error extracting listing: {e}")
                        continue

                # Scroll down
                self.driver.execute_script(
                    'arguments[0].scrollTop = arguments[0].scrollHeight',
                    results_panel
                )
                time.sleep(2)

                # Check if we've reached the bottom
                new_height = self.driver.execute_script('return arguments[0].scrollHeight', results_panel)
                if new_height == last_height:
                    scroll_attempts += 1
                else:
                    scroll_attempts = 0
                last_height = new_height

            logger.info(f"Finished scraping. Total agents found: {len(agents)}")

        except Exception as e:
            logger.error(f"Error scraping Google Maps: {e}")

        return agents

    def extract_agent_from_listing(self, listing) -> Optional[Dict]:
        """
        Extract agent information from a Google Maps listing

        Args:
            listing: Selenium WebElement of the listing

        Returns:
            Dictionary with agent information
        """
        try:
            # Click on the listing to get more details
            listing.click()
            time.sleep(2)

            agent_data = {}

            # Extract name
            try:
                name_element = self.driver.find_element(By.CSS_SELECTOR, 'h1.DUwDvf')
                agent_data['name'] = name_element.text
            except:
                agent_data['name'] = 'Unknown'

            # Extract rating
            try:
                rating_element = self.driver.find_element(By.CSS_SELECTOR, 'div.F7nice span[aria-label*="stars"]')
                rating_text = rating_element.get_attribute('aria-label')
                agent_data['rating'] = rating_text
            except:
                agent_data['rating'] = 'No rating'

            # Extract address
            try:
                address_button = self.driver.find_element(By.CSS_SELECTOR, 'button[data-item-id="address"]')
                agent_data['address'] = address_button.get_attribute('aria-label').replace('Address: ', '')
            except:
                agent_data['address'] = 'No address'

            # Extract phone
            try:
                phone_button = self.driver.find_element(By.CSS_SELECTOR, 'button[data-item-id*="phone"]')
                agent_data['phone'] = phone_button.get_attribute('aria-label').replace('Phone: ', '')
            except:
                agent_data['phone'] = 'No phone'

            # Extract website
            try:
                website_button = self.driver.find_element(By.CSS_SELECTOR, 'a[data-item-id="authority"]')
                agent_data['website'] = website_button.get_attribute('href')
            except:
                agent_data['website'] = 'No website'

            # Extract description/category
            try:
                category_element = self.driver.find_element(By.CSS_SELECTOR, 'button.DkEaL')
                agent_data['category'] = category_element.text
            except:
                agent_data['category'] = 'Real estate agency'

            # Estimate if it's a small agency
            agent_data['estimated_size'] = self.estimate_company_size(agent_data)
            agent_data['decision_maker_role'] = self.identify_decision_maker_role(agent_data)
            agent_data['scraped_at'] = datetime.now().isoformat()

            return agent_data

        except Exception as e:
            logger.debug(f"Error extracting agent data: {e}")
            return None

    def estimate_company_size(self, agent_data: Dict) -> str:
        """
        Estimate company size based on available information

        Args:
            agent_data: Dictionary with agent information

        Returns:
            Estimated size category
        """
        name = agent_data.get('name', '').lower()

        # Keywords that suggest larger agencies
        large_indicators = ['group', 'international', 'worldwide', 'network', 'holdings']

        # Keywords that suggest smaller agencies
        small_indicators = ['boutique', 'independent', 'family', 'local']

        for indicator in large_indicators:
            if indicator in name:
                return 'Likely Large (10+ people)'

        for indicator in small_indicators:
            if indicator in name:
                return 'Likely Small (< 10 people)'

        # Default assumption for local Brussels agencies
        return 'Likely Small (< 10 people)'

    def identify_decision_maker_role(self, agent_data: Dict) -> str:
        """
        Identify the likely decision maker role

        Args:
            agent_data: Dictionary with agent information

        Returns:
            Decision maker role
        """
        size = agent_data.get('estimated_size', '')

        if 'Small' in size:
            return 'Owner/Managing Director'
        else:
            return 'Branch Manager/Regional Director'

    def is_small_agency(self, agent_data: Dict) -> bool:
        """
        Check if the agency is likely small (< 10 people)

        Args:
            agent_data: Dictionary with agent information

        Returns:
            True if likely small agency
        """
        size = agent_data.get('estimated_size', '')
        name = agent_data.get('name', '').lower()

        # Filter out large chains
        large_chains = ['era', 'century 21', 'engel', 'remax', 'coldwell banker',
                       'sotheby', 'knight frank', 'savills', 'cushman']

        for chain in large_chains:
            if chain in name:
                return False

        # Prefer agencies marked as small
        if 'Small' in size:
            return True

        # Include unknowns but prioritize those with clear small indicators
        return True

    def scrape_immoweb_agencies(self) -> List[Dict]:
        """
        Scrape real estate agencies from Immoweb.be

        Returns:
            List of agency dictionaries
        """
        agencies = []

        try:
            url = "https://www.immoweb.be/en/agencies"
            logger.info(f"Scraping Immoweb agencies: {url}")
            self.driver.get(url)
            time.sleep(3)

            # Look for Brussels agencies
            # Note: This is a simplified version - actual implementation would need
            # to navigate through the site structure

        except Exception as e:
            logger.error(f"Error scraping Immoweb: {e}")

        return agencies

    def save_to_csv(self, filename: str = 'brussels_real_estate_agents.csv'):
        """
        Save scraped agents to CSV file

        Args:
            filename: Output CSV filename
        """
        if not self.agents:
            logger.warning("No agents to save")
            return

        df = pd.DataFrame(self.agents)
        df.to_csv(filename, index=False, encoding='utf-8')
        logger.info(f"Saved {len(self.agents)} agents to {filename}")

    def save_to_json(self, filename: str = 'brussels_real_estate_agents.json'):
        """
        Save scraped agents to JSON file

        Args:
            filename: Output JSON filename
        """
        if not self.agents:
            logger.warning("No agents to save")
            return

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.agents, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved {len(self.agents)} agents to {filename}")

    def run(self, target_count: int = 100):
        """
        Run the scraper

        Args:
            target_count: Target number of agents to scrape
        """
        try:
            logger.info(f"Starting scraper - target: {target_count} agents")

            # Search queries for Brussels real estate agents
            queries = [
                "real estate agent Brussels Belgium",
                "immobilier Bruxelles",
                "vastgoed makelaar Brussel",
                "agence immobiliere Bruxelles",
            ]

            for query in queries:
                if len(self.agents) >= target_count:
                    break

                logger.info(f"Searching with query: {query}")
                agents = self.scrape_google_maps(query, max_results=target_count - len(self.agents))

                # Add unique agents only
                existing_names = {agent['name'] for agent in self.agents}
                new_agents = [agent for agent in agents if agent['name'] not in existing_names]

                self.agents.extend(new_agents)
                logger.info(f"Total unique agents: {len(self.agents)}")

                # Be polite - wait between queries
                if len(self.agents) < target_count:
                    time.sleep(5)

            # Save results
            self.save_to_csv()
            self.save_to_json()

            # Print summary
            logger.info("=" * 60)
            logger.info(f"SCRAPING COMPLETE")
            logger.info(f"Total agents scraped: {len(self.agents)}")
            logger.info(f"Small agencies (< 10 people): {sum(1 for a in self.agents if 'Small' in a.get('estimated_size', ''))}")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"Error in scraper: {e}")
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Browser closed")


def main():
    """Main entry point"""
    scraper = BrusselsRealEstateAgentScraper()
    scraper.run(target_count=100)


if __name__ == '__main__':
    main()
