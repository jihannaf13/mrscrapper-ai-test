import requests
from bs4 import BeautifulSoup
import time
import sys
from typing import Dict, List, Optional
import re
import logging
from datetime import datetime
import os

class AMGRScraper:
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://www.amgr.org/frm_directorySearch.cfm"
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Setup logging to file
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging to write DEBUG messages to amgr_scraper.log file"""
        # Create logger
        self.logger = logging.getLogger('AMGRScraper')
        self.logger.setLevel(logging.DEBUG)
        
        # Create file handler
        log_filename = f"logs/amgr_scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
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
            print("Fetching form data from AMGR website...")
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
    
    def submit_search(self, state: str, member: str, breed: str) -> Optional[BeautifulSoup]:
        """Submit search form with given parameters"""
        try:
            # Get form data first
            form_data = self.get_form_data()
            if not form_data:
                print("Failed to get form data")
                return None
            
            # Build POST data with direct field mapping
            post_data = {
                'stateID': '',
                'memberID': '',
                'breedID': '',
                'Submit': 'Submit'
            }
            
            # Add any hidden fields from form_data
            for key, value in form_data.items():
                if isinstance(value, str):  # Hidden fields are stored as strings
                    post_data[key] = value
                    self.logger.debug(f"Added hidden/submit field: {key} = {value}")
            
            # Find and set the correct values for our search parameters
            if 'stateID' in form_data and isinstance(form_data['stateID'], list):
                state_value = self.find_option_value(form_data['stateID'], state)
                if state_value is not None:
                    post_data['stateID'] = state_value
                else:
                    print(f"Warning: Could not find state '{state}'")
            
            if 'memberID' in form_data and isinstance(form_data['memberID'], list):
                member_value = self.find_option_value(form_data['memberID'], member)
                if member_value is not None:
                    post_data['memberID'] = member_value
                else:
                    print(f"Warning: Could not find member '{member}'")
            
            if 'breedID' in form_data and isinstance(form_data['breedID'], list):
                breed_value = self.find_option_value(form_data['breedID'], breed)
                if breed_value is not None:
                    post_data['breedID'] = breed_value
                else:
                    print(f"Warning: Could not find breed '{breed}'")
            
            self.logger.debug(f"Final POST data: {post_data}")
            
            # Submit the form
            print(f"Submitting search for: State='{state}', Member='{member}', Breed='{breed}'")
            response = self.session.post(self.base_url, data=post_data)
            response.raise_for_status()
            
            return BeautifulSoup(response.content, 'html.parser')
            
        except Exception as e:
            print(f"Error submitting search: {e}")
            return None
    
    def extract_table_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract data from tables in the response"""
        results = []
        
        # Find all tables
        tables = soup.find_all('table')
        self.logger.debug(f"Found {len(tables)} tables on results page")
        
        for i, table in enumerate(tables):
            self.logger.debug(f"Examining table {i+1}")
            
            rows = table.find_all('tr')
            if not rows:
                self.logger.debug(f"Table {i+1} has no rows, skipping")
                continue
            
            self.logger.debug(f"Table {i+1} has {len(rows)} rows")
            
            if len(rows) < 2:  # Need at least header + 1 data row
                self.logger.debug(f"Table {i+1} has no rows, skipping")
                continue
            
            # Check if this looks like a results table
            header_row = rows[0]
            header_cells = header_row.find_all(['th', 'td'])
            header_texts = [cell.get_text(strip=True).lower() for cell in header_cells]
            
            if any(keyword in ' '.join(header_texts) for keyword in ['action', 'state', 'name', 'farm', 'phone']):
                self.logger.debug(f"Table {i+1} appears to be a results table")
                
                # Check for nested tables in cells
                nested_tables = table.find_all('table')
                if len(nested_tables) > 1:  # Current table + nested tables
                    # Use the nested table instead
                    nested_table = nested_tables[1]  # Skip the current table itself
                    nested_rows = nested_table.find_all('tr')
                    self.logger.debug(f"Found nested table with {len(nested_rows)} rows")
                    rows = nested_rows
                
                table_results = self._extract_from_table(rows)
                results.extend(table_results)
        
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
        """Display results in a formatted CLI table"""
        if not results:
            print("\nNo results found.")
            return
        
        print(f"\n=== SEARCH RESULTS ({len(results)} records found) ===")
        print("=" * 60)
        
        # Get all unique headers
        all_headers = set()
        for result in results:
            all_headers.update(result.keys())
        
        headers = list(all_headers)
        
        # Calculate column widths
        col_widths = {}
        for header in headers:
            col_widths[header] = max(
                len(header),
                max(len(str(result.get(header, ''))) for result in results)
            )
        
        # Print headers
        header_line = " | ".join(header.ljust(col_widths[header]) for header in headers)
        print(header_line)
        print("-" * len(header_line))
        
        # Print data rows
        for i, result in enumerate(results, 1):
            row_line = " | ".join(
                str(result.get(header, '')).ljust(col_widths[header]) 
                for header in headers
            )
            print(f"{row_line}")
        
        print("=" * 60)
    
    def scrape(self, state: str = "Kansas", member: str = "Dwight Elmore", breed: str = "American Red"):
        """Main scraping method"""
        print("AMGR Directory Scraper")
        print("=" * 30)
        
        # Submit search
        soup = self.submit_search(state, member, breed)
        if not soup:
            print("Failed to submit search")
            return
        
        # Extract results
        results = self.extract_table_data(soup)
        
        # Display results
        self.display_results(results)
        
        return results

def main():
    # Intialize Folder
    os.makedirs('results', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    """Main function with command line interface"""
    scraper = AMGRScraper()
    
    # Default values from the example
    default_state = "Kansas"
    default_member = "Dwight Elmore"
    default_breed = "American Red"
    
    print("AMGR Directory Web Scraper")
    print("=" * 40)
    print("\nDefault search parameters:")
    print(f"State: {default_state}")
    print(f"Member: {default_member}")
    print(f"Breed: {default_breed}")
    
    # Ask user if they want to use default values or customize
    use_defaults = input("\nUse default values? (y/n): ").lower().strip()
    
    if use_defaults == 'n' or use_defaults == 'no':
        state = input(f"Enter state (default: {default_state}): ").strip() or default_state
        member = input(f"Enter member name (default: {default_member}): ").strip() or default_member
        breed = input(f"Enter breed (default: {default_breed}): ").strip() or default_breed
    else:
        state = default_state
        member = default_member
        breed = default_breed
    
    # Perform scraping
    try:
        results = scraper.scrape(state, member, breed)
        
        if results:
            # Ask if user wants to save results
            save_results = input("\nSave results to file? (y/n): ").lower().strip()
            if save_results == 'y' or save_results == 'yes':
                filename = f"results/amgr_results_{int(time.time())}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"AMGR Search Results\n")
                    f.write(f"State: {state}\n")
                    f.write(f"Member: {member}\n")
                    f.write(f"Breed: {breed}\n")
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