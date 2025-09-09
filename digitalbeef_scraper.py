import requests
from bs4 import BeautifulSoup
import time
import sys
from typing import Dict, List, Optional
import re
import logging
from datetime import datetime
import os

class DigitalBeefScraper:
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://shorthorn.digitalbeef.com/"
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Setup logging to file
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging to write DEBUG messages to digitalbeef_scraper.log file"""
        # Create logger
        self.logger = logging.getLogger('DigitalBeefScraper')
        self.logger.setLevel(logging.DEBUG)
        
        # Create file handler
        log_filename = f"logs/digitalbeef_scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(log_filename, mode='w', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Add handler to logger
        self.logger.addHandler(file_handler)
        
        print(f"Debug logging enabled. Log file: {log_filename}")
    
    def get_form_data(self) -> Dict:
        """Extract form data and available options from the search page"""
        try:
            print("Fetching form data from DigitalBeef website...")
            response = self.session.get(self.base_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            form_data = {}
            
            # Find all select elements and their options
            selects = soup.find_all('select')
            self.logger.debug(f"Found {len(selects)} select elements")
            
            for i, select in enumerate(selects):
                name = select.get('name')
                self.logger.debug(f"Select {i+1} - name: '{name}'")
                
                if name:
                    options = []
                    for option in select.find_all('option'):
                        value = option.get('value', '')
                        text = option.get_text(strip=True)
                        if text:  # Include options even if value is empty
                            options.append({'value': value, 'text': text})
                    
                    form_data[name] = options
                    self.logger.debug(f"Found {len(options)} options for '{name}'")
                    # Show first few options for debugging
                    for j, opt in enumerate(options[:5]):
                        self.logger.debug(f"  Option {j+1}: value='{opt['value']}', text='{opt['text']}'")
                    if len(options) > 5:
                        self.logger.debug(f"  ... and {len(options)-5} more options")
            
            # Find hidden inputs and other form elements
            inputs = soup.find_all('input')
            self.logger.debug(f"Found {len(inputs)} input elements")
            
            for input_elem in inputs:
                input_type = input_elem.get('type', '')
                name = input_elem.get('name', '')
                value = input_elem.get('value', '')
                
                if name and input_type in ['hidden', 'submit']:
                    self.logger.debug(f"Input - type: '{input_type}', name: '{name}', value: '{value}'")
                    if name not in form_data:
                        form_data[name] = value
            
            self.logger.debug(f"Final form_data keys: {list(form_data.keys())}")
            return form_data
            
        except Exception as e:
            print(f"Error fetching form data: {e}")
            return {}
    
    def find_option_value(self, options: List[Dict], search_text: str) -> Optional[str]:
        """Find the value for a given option text"""
        self.logger.debug(f"Searching for '{search_text}' in {len(options)} options")
        
        # First try exact match
        for option in options:
            if option['text'].strip().lower() == search_text.lower():
                self.logger.debug(f"Exact match found: '{option['text']}' -> '{option['value']}'")
                return option['value']
        
        # Then try partial match
        for option in options:
            if search_text.lower() in option['text'].lower():
                self.logger.debug(f"Partial match found: '{option['text']}' -> '{option['value']}'")
                return option['value']
        
        self.logger.debug(f"No match found for '{search_text}'")
        return None
    
    def submit_ranch_search(self, search_location: str = "", herd_prefix: str = "", member_id: str = "", name: str = "", city: str = "") -> Optional[BeautifulSoup]:
        """Submit Ranch Search using the direct API endpoint"""
        try:
            # Build the API URL with parameters
            api_url = "https://shorthorn.digitalbeef.com/modules/DigitalBeef-Landing/ajax/search_results_ranch.php"
            
            # Parse location to match API format (e.g., "United States - Michigan" -> "United States|MI")
            location_param = ""
            if search_location:
                if "United States - " in search_location:
                    state_name = search_location.replace("United States - ", "")
                    # Map common state names to abbreviations
                    state_map = {
                        "Michigan": "MI", "Kansas": "KS", "Texas": "TX", "California": "CA",
                        "Florida": "FL", "New York": "NY", "Illinois": "IL", "Ohio": "OH",
                        "Pennsylvania": "PA", "Georgia": "GA", "North Carolina": "NC",
                        "Virginia": "VA", "Washington": "WA", "Arizona": "AZ", "Massachusetts": "MA",
                        "Tennessee": "TN", "Indiana": "IN", "Missouri": "MO", "Maryland": "MD",
                        "Wisconsin": "WI", "Colorado": "CO", "Minnesota": "MN", "South Carolina": "SC",
                        "Alabama": "AL", "Louisiana": "LA", "Kentucky": "KY", "Oregon": "OR",
                        "Oklahoma": "OK", "Connecticut": "CT", "Utah": "UT", "Iowa": "IA",
                        "Nevada": "NV", "Arkansas": "AR", "Mississippi": "MS", "Kansas": "KS",
                        "New Mexico": "NM", "Nebraska": "NE", "West Virginia": "WV", "Idaho": "ID",
                        "Hawaii": "HI", "New Hampshire": "NH", "Maine": "ME", "Montana": "MT",
                        "Rhode Island": "RI", "Delaware": "DE", "South Dakota": "SD", "North Dakota": "ND",
                        "Alaska": "AK", "Vermont": "VT", "Wyoming": "WY"
                    }
                    state_abbr = state_map.get(state_name, state_name[:2].upper())
                    location_param = f"United States|{state_abbr}"
                else:
                    location_param = search_location
            
            # Build query parameters
            params = {
                'u': name if name else '',  # Name parameter
                'p': herd_prefix if herd_prefix else '',  # Herd prefix
                'o': member_id if member_id else '0',  # Member ID (default to 0)
                'l': location_param,  # Location
                'v': '',  # Unknown parameter, keeping empty
                'herd_code': herd_prefix if herd_prefix else '',  # Herd code (same as prefix)
                'ranch_id': member_id if member_id else '',  # Ranch ID
                'address_city': city if city else '',  # City
                't': '567'  # Timestamp or token (using example value)
            }
            
            self.logger.debug(f"API URL: {api_url}")
            self.logger.debug(f"Query parameters: {params}")
            
            print(f"Fetching ranch data from API: Location='{search_location}', Herd Prefix='{herd_prefix}', Member ID='{member_id}', Name='{name}', City='{city}'")
            
            # Make GET request to the API
            response = self.session.get(api_url, params=params)
            response.raise_for_status()
            
            self.logger.debug(f"API Response status: {response.status_code}")
            self.logger.debug(f"API Response content length: {len(response.content)}")
            
            return BeautifulSoup(response.content, 'html.parser')
            
        except Exception as e:
            print(f"Error fetching ranch data from API: {e}")
            self.logger.error(f"API request failed: {e}")
            return None
    
    def extract_table_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract ranch data from the API response HTML table"""
        results = []
        
        try:
            # Find all table rows (skip header rows)
            rows = soup.find_all('tr')
            
            for row in rows:
                # Skip header rows and rows without proper structure
                cells = row.find_all('td')
                if len(cells) < 7:  # Should have 7 columns
                    continue
                    
                if 'Profiles Matched' in row.get_text():
                    continue
                    
                # Skip column header row
                if 'Member #' in row.get_text():
                    continue
                
                try:
                    # Extract data from each column
                    member_type = cells[0].get_text(strip=True)  # Type (AA)
                    
                    # Member number - extract from link or text
                    member_cell = cells[1]
                    member_link = member_cell.find('a')
                    if member_link:
                        member_id = member_link.get_text(strip=True)
                    else:
                        member_id = member_cell.get_text(strip=True)
                    
                    prefix = cells[2].get_text(strip=True)  # Prefix
                    member_name = cells[3].get_text(strip=True)  # Member Name
                    dba = cells[4].get_text(strip=True)  # DBA
                    city = cells[5].get_text(strip=True)  # City
                    state = cells[6].get_text(strip=True)  # State/Prov
                    
                    # Only add if we have essential data
                    if member_id and member_name:
                        ranch_data = {
                            'Type': member_type,
                            'Member_ID': member_id,
                            'Prefix': prefix if prefix else '',
                            'Member_Name': member_name,
                            'DBA': dba if dba else '',
                            'City': city,
                            'State': state
                        }
                        
                        results.append(ranch_data)
                        self.logger.debug(f"Extracted ranch: {ranch_data}")
                        
                except Exception as e:
                    self.logger.debug(f"Failed to parse row: {e}")
                    continue
        
        except Exception as e:
            self.logger.error(f"Error extracting table data: {e}")
        
        self.logger.debug(f"Total extracted results: {len(results)}")
        return results
    
    def _extract_from_table(self, rows: List) -> List[Dict]:
        """Extract data from table rows"""
        if not rows:
            return []
        
        # Get headers
        header_row = rows[0]
        header_cells = header_row.find_all(['th', 'td'])
        headers = []
        
        for cell in header_cells:
            header_text = cell.get_text(strip=True)
            if header_text:
                headers.append(header_text)
            else:
                headers.append(f"Column_{len(headers)+1}")
        
        if not headers:
            self.logger.debug(f"Table has no identifiable headers, skipping")
            return []
        
        # Extract data rows
        results = []
        for row_idx, row in enumerate(rows[1:], 1):
            cells = row.find_all(['td', 'th'])
            if not cells:
                continue
            
            row_data = {}
            for i, cell in enumerate(cells):
                if i < len(headers):
                    cell_text = cell.get_text(strip=True)
                    row_data[headers[i]] = cell_text
            
            if any(row_data.values()):  # Only add if row has some data
                results.append(row_data)
                self.logger.debug(f"Added row {row_idx}: {row_data}")
        
        self.logger.debug(f"Table contributed {len(results)} results")
        return results
    
    def display_results(self, results: List[Dict]):
        """Display results in a formatted table"""
        if not results:
            print("No results found.")
            return
        
        print(f"\nFound {len(results)} ranch(es):")
        print("=" * 120)
        print(f"{'Type':<6} {'Member ID':<12} {'Prefix':<8} {'Member Name':<25} {'DBA':<20} {'City':<15} {'State':<5}")
        print("-" * 120)
        
        for ranch in results:
            print(f"{ranch.get('Type', ''):<6} "
                  f"{ranch.get('Member_ID', ''):<12} "
                  f"{ranch.get('Prefix', ''):<8} "
                  f"{ranch.get('Member_Name', '')[:25]:<25} "
                  f"{ranch.get('DBA', '')[:20]:<20} "
                  f"{ranch.get('City', ''):<15} "
                  f"{ranch.get('State', ''):<5}")
        
        print("=" * 120)
    
    def scrape(self, search_location: str = "United States - Kansas", herd_prefix: str = "", member_id: str = "", name: str = "", city: str = ""):
        """Main scraping method"""
        print(f"Starting DigitalBeef Ranch Search...")
        print(f"Target: {self.base_url}")
        
        # No need to get form data anymore - directly call the API
        soup = self.submit_ranch_search(search_location, herd_prefix, member_id, name, city)
        
        if soup:
            results = self.extract_table_data(soup)
            
            if results:
                self.display_results(results)
            else:
                print("No results found.")  
        else:
            print("Failed to fetch data from API.")
        
        return results

def main():
    # Initialize Folders
    os.makedirs('results', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    """Main function with command line interface"""
    scraper = DigitalBeefScraper()
    
    # Default values
    default_location = "United States - Kansas"
    default_herd_prefix = ""
    default_member_id = ""
    default_name = ""
    default_city = ""
    
    print("DigitalBeef Ranch Search Web Scraper")
    print("=" * 45)
    print("\nYou can fill any combination of the following fields:")
    print(f"Search Location (dropdown): {default_location}")
    print(f"Herd Prefix: {default_herd_prefix}")
    print(f"Member ID: {default_member_id}")
    print(f"Name: {default_name}")
    print(f"City: {default_city}")
    
    # Ask user for input
    use_defaults = input("\nUse default search location only? (y/n): ").lower().strip()
    
    if use_defaults == 'n' or use_defaults == 'no':
        search_location = input(f"Enter search location (default: {default_location}): ").strip() or default_location
        herd_prefix = input(f"Enter herd prefix (optional): ").strip()
        member_id = input(f"Enter member ID (optional): ").strip()
        name = input(f"Enter name (optional): ").strip()
        city = input(f"Enter city (optional): ").strip()
    else:
        search_location = default_location
        herd_prefix = default_herd_prefix
        member_id = default_member_id
        name = default_name
        city = default_city
    
    # Perform scraping
    try:
        results = scraper.scrape(search_location, herd_prefix, member_id, name, city)
        
        if results:
            # Ask if user wants to save results
            save_results = input("\nSave results to file? (y/n): ").lower().strip()
            if save_results == 'y' or save_results == 'yes':
                filename = f"results/digitalbeef_results_{int(time.time())}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Digital Beef Ranch Search Results\n")
                    f.write(f"Search Location: {search_location}\n")
                    f.write(f"Herd Prefix: {herd_prefix}\n")
                    f.write(f"Member ID: {member_id}\n")
                    f.write(f"Name: {name}\n")
                    f.write(f"City: {city}\n")
                    f.write(f"Results: {len(results)} records\n\n")
                    
                    for i, result in enumerate(results, 1):
                        f.write(f"Record {i}:\n")
                        for key, value in result.items():
                            f.write(f"  {key}: {value}\n")
                        f.write("\n")
                
                print(f"Results saved to {filename}")
        
    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
    except Exception as e:
        print(f"\nError during scraping: {e}")

if __name__ == "__main__":
    main()