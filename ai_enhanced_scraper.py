import os
import json
import re
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
from dataclasses import dataclass
from enum import Enum
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
try:
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Install it with: pip install python-dotenv")
    print("Alternatively, set GEMINI_API_KEY as a system environment variable.")

# Import scraper
from amgr_scraper import AMGRScraper
from digitalbeef_scraper import DigitalBeefScraper

class ValidationLevel(Enum):
    BASIC = "basic"
    DETAILED = "detailed"
    COMPREHENSIVE = "comprehensive"

class ScraperType(Enum):
    AMGR = "amgr"
    DIGITALBEEF = "digitalbeef"

@dataclass
class ScrapingCommand:
    action: str
    scraper_type: ScraperType = ScraperType.AMGR
    # AMGR fields
    state: Optional[str] = None
    member: Optional[str] = None
    breed: Optional[str] = None
    # DigitalBeef fields
    search_location: Optional[str] = None
    herd_prefix: Optional[str] = None
    member_id: Optional[str] = None
    name: Optional[str] = None
    city: Optional[str] = None
    filters: Optional[Dict] = None
    output_format: str = "table"

@dataclass
class ValidationResult:
    is_valid: bool
    confidence_score: float
    issues: List[str]
    suggestions: List[str]
    data_quality_score: float

class AIEnhancedScraper:
    def __init__(self, gemini_api_key: str = None):
        """Initialize the AI-enhanced scraper with Gemini integration"""
        self.amgr_scraper = AMGRScraper()
        self.digitalbeef_scraper = DigitalBeefScraper()
        self.setup_logging()
        
        # Initialize chat history tracking
        self.chat_history = []
        self.session_start_time = datetime.now()
        
        # Initialize Gemini AI
        if not gemini_api_key:
            gemini_api_key = os.getenv('GEMINI_API_KEY')
        
        if not gemini_api_key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY environment variable or pass it directly.")
        
        genai.configure(api_key=gemini_api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        
        self.logger.info("AI Enhanced Scraper initialized successfully")
    
    def setup_logging(self):
        """Setup logging for the AI enhanced scraper"""
        self.logger = logging.getLogger('AIEnhancedScraper')
        self.logger.setLevel(logging.INFO)
        
        # Create logs directory if it doesn't exist
        os.makedirs('logs', exist_ok=True)
        
        log_filename = f"logs/ai_scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(log_filename, mode='w', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        print(f"AI Enhanced Scraper logging to: {log_filename}")
    
    def process_natural_language_command(self, user_input: str, scraper_type: ScraperType) -> ScrapingCommand:
        """Process natural language input and convert to scraping command"""
        self.logger.info(f"Processing natural language command: {user_input} for {scraper_type.value}")
        
        if scraper_type == ScraperType.AMGR:
            # Create a detailed prompt for AMGR
            prompt = f"""
            You are an AI assistant that converts natural language commands into structured scraping instructions for the American Meat Goat Registry (AMGR) website.
            
            The scraper can search for breeders using these parameters:
            - state: US state name (e.g., "Kansas", "Texas", "California")
            - member: Breeder/member name (e.g., "Dwight Elmore", "John Smith")
            - breed: Goat breed (e.g., "American Red", "Boer", "Kiko")
            
            User input: "{user_input}"
            
            Please analyze this input and return a JSON response with the following structure:
            {{
                "action": "search",
                "scraper_type": "amgr",
                "state": "extracted state name or null",
                "member": "extracted member name or null",
                "breed": "extracted breed name or null",
                "filters": {{}},
                "output_format": "table"
            }}
            
            Return only the JSON response, no additional text.
            """
        else:  # DigitalBeef
            prompt = f"""
            You are an AI assistant that converts natural language commands into structured scraping instructions for the DigitalBeef Ranch Search website.
            
            The scraper can search for ranches using these parameters:
            - search_location: Location (e.g., "United States - Kansas", "United States - Texas")
            - herd_prefix: Ranch herd prefix
            - member_id: Member ID number
            - name: Ranch/member name
            - city: City name
            
            User input: "{user_input}"
            
            Please analyze this input and return a JSON response with the following structure:
            {{
                "action": "search",
                "scraper_type": "digitalbeef",
                "search_location": "extracted location or null",
                "herd_prefix": "extracted herd prefix or null",
                "member_id": "extracted member ID or null",
                "name": "extracted name or null",
                "city": "extracted city or null",
                "filters": {{}},
                "output_format": "table"
            }}
            
            Return only the JSON response, no additional text.
            """
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean up the response to extract JSON
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].strip()
            
            # Parse the JSON response
            command_data = json.loads(response_text)
            
            if scraper_type == ScraperType.AMGR:
                command = ScrapingCommand(
                    action=command_data.get('action', 'search'),
                    scraper_type=ScraperType.AMGR,
                    state=command_data.get('state'),
                    member=command_data.get('member'),
                    breed=command_data.get('breed'),
                    filters=command_data.get('filters', {}),
                    output_format=command_data.get('output_format', 'table')
                )
            else:  # DigitalBeef
                command = ScrapingCommand(
                    action=command_data.get('action', 'search'),
                    scraper_type=ScraperType.DIGITALBEEF,
                    search_location=command_data.get('search_location'),
                    herd_prefix=command_data.get('herd_prefix'),
                    member_id=command_data.get('member_id'),
                    name=command_data.get('name'),
                    city=command_data.get('city'),
                    filters=command_data.get('filters', {}),
                    output_format=command_data.get('output_format', 'table')
                )
            
            self.logger.info(f"Parsed command: {command}")
            return command
            
        except Exception as e:
            self.logger.error(f"Error processing natural language command: {e}")
            return self._fallback_command_parsing(user_input, scraper_type)
    
    def _fallback_command_parsing(self, user_input: str, scraper_type: ScraperType) -> ScrapingCommand:
        """Fallback method to parse commands using regex patterns"""
        self.logger.info("Using fallback command parsing")
        
        if scraper_type == ScraperType.AMGR:
            # Common US states
            states = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 
                     'Florida', 'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 
                     'Louisiana', 'Maine', 'Maryland', 'Massachusetts', 'Michigan', 'Minnesota', 'Mississippi', 
                     'Missouri', 'Montana', 'Nebraska', 'Nevada', 'New Hampshire', 'New Jersey', 'New Mexico', 
                     'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon', 'Pennsylvania', 
                     'Rhode Island', 'South Carolina', 'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont', 
                     'Virginia', 'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']
            
            # Common goat breeds
            breeds = ['American Red', 'Boer', 'Kiko', 'Spanish', 'Myotonic', 'Savanna', 'Nubian', 'Alpine']
            
            command = ScrapingCommand(action='search', scraper_type=ScraperType.AMGR)
            
            # Extract state
            for state in states:
                if state.lower() in user_input.lower():
                    command.state = state
                    break
            
            # Extract breed
            for breed in breeds:
                if breed.lower() in user_input.lower():
                    command.breed = breed
                    break
            
            # Extract potential member names (capitalized words that might be names)
            name_pattern = r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'
            names = re.findall(name_pattern, user_input)
            if names:
                command.member = names[0]
        
        else:  # DigitalBeef
            command = ScrapingCommand(action='search', scraper_type=ScraperType.DIGITALBEEF)
            
            # Extract location patterns
            if 'kansas' in user_input.lower():
                command.search_location = "United States - Kansas"
            elif 'texas' in user_input.lower():
                command.search_location = "United States - Texas"
            elif 'michigan' in user_input.lower():
                command.search_location = "United States - Michigan"
            
            # Extract potential names
            name_pattern = r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'
            names = re.findall(name_pattern, user_input)
            if names:
                command.name = names[0]
        
        return command
    
    def validate_output(self, results: List[Dict], validation_level: ValidationLevel = ValidationLevel.DETAILED) -> ValidationResult:
        """Validate the scraped output using AI analysis"""
        self.logger.info(f"Validating output with {len(results)} results at {validation_level.value} level")
        
        if not results:
            return ValidationResult(
                is_valid=False,
                confidence_score=0.0,
                issues=["No results found"],
                suggestions=["Try different search parameters"],
                data_quality_score=0.0
            )
        
        # Prepare data summary for AI analysis
        data_summary = {
            "total_records": len(results),
            "sample_records": results[:3],  # First 3 records for analysis
            "field_names": list(results[0].keys()) if results else [],
            "data_types": self._analyze_data_types(results)
        }
        
        prompt = f"""
        You are a data quality analyst. Analyze the following scraped data from the American Meat Goat Registry website and provide a validation assessment.
        
        Data Summary:
        {json.dumps(data_summary, indent=2)}
        
        Please analyze the data quality and return a JSON response with:
        {{
            "is_valid": boolean,
            "confidence_score": float (0.0 to 1.0),
            "issues": ["list of identified issues"],
            "suggestions": ["list of improvement suggestions"],
            "data_quality_score": float (0.0 to 1.0)
        }}
        
        Consider these validation criteria:
        1. Data completeness (missing fields, empty values)
        2. Data consistency (format consistency across records)
        3. Data accuracy (realistic values, proper formatting)
        4. Expected field presence (Action, State, Name, Farm, Phone, Website)
        5. Duplicate detection
        
        Validation Level: {validation_level.value}
        
        Return only the JSON response.
        """
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean up the response
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].strip()
            
            validation_data = json.loads(response_text)
            
            result = ValidationResult(
                is_valid=validation_data.get('is_valid', True),
                confidence_score=validation_data.get('confidence_score', 0.8),
                issues=validation_data.get('issues', []),
                suggestions=validation_data.get('suggestions', []),
                data_quality_score=validation_data.get('data_quality_score', 0.8)
            )
            
            self.logger.info(f"Validation result: {result}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in AI validation: {e}")
            # Fallback validation
            return self._fallback_validation(results)
    
    def _analyze_data_types(self, results: List[Dict]) -> Dict[str, str]:
        """Analyze data types in the results"""
        if not results:
            return {}
        
        data_types = {}
        sample = results[0]
        
        for key, value in sample.items():
            if isinstance(value, str):
                if re.match(r'^\(\d{3}\)\s?\d{3}-\d{4}$', value):
                    data_types[key] = 'phone'
                elif re.match(r'^https?://', value):
                    data_types[key] = 'url'
                elif '@' in value:
                    data_types[key] = 'email'
                else:
                    data_types[key] = 'text'
            else:
                data_types[key] = type(value).__name__
        
        return data_types
    
    def _fallback_validation(self, results: List[Dict]) -> ValidationResult:
        """Fallback validation using basic rules"""
        issues = []
        suggestions = []
        
        # Check for empty results
        if not results:
            issues.append("No data found")
            suggestions.append("Verify search parameters")
            return ValidationResult(False, 0.0, issues, suggestions, 0.0)
        
        # Check for expected fields
        expected_fields = ['Action', 'State', 'Name', 'Farm', 'Phone']
        sample = results[0]
        missing_fields = [field for field in expected_fields if field not in sample]
        
        if missing_fields:
            issues.append(f"Missing expected fields: {missing_fields}")
            suggestions.append("Check table extraction logic")
        
        # Check for empty values
        empty_count = sum(1 for record in results for value in record.values() if not str(value).strip())
        total_values = sum(len(record) for record in results)
        
        if empty_count > total_values * 0.3:  # More than 30% empty
            issues.append("High percentage of empty values")
            suggestions.append("Improve data extraction accuracy")
        
        # Calculate basic quality score
        quality_score = max(0.0, 1.0 - (len(issues) * 0.2) - (empty_count / total_values))
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence_score=0.7,
            issues=issues,
            suggestions=suggestions,
            data_quality_score=quality_score
        )
    
    def add_to_chat_history(self, user_input: str, command: ScrapingCommand, results: List[Dict], validation: ValidationResult):
        """Add an interaction to the chat history"""
        interaction = {
            'timestamp': datetime.now().isoformat(),
            'user_input': user_input,
            'interpreted_command': {
                'scraper_type': command.scraper_type.value,
                'action': command.action,
                'parameters': {
                    'state': command.state,
                    'member': command.member,
                    'breed': command.breed,
                    'search_location': command.search_location,
                    'herd_prefix': command.herd_prefix,
                    'member_id': command.member_id,
                    'name': command.name,
                    'city': command.city
                }
            },
            'results_count': len(results),
            'validation': {
                'is_valid': validation.is_valid,
                'confidence_score': validation.confidence_score,
                'data_quality_score': validation.data_quality_score,
                'issues': validation.issues,
                'suggestions': validation.suggestions
            }
        }
        self.chat_history.append(interaction)
    
    def save_chat_history(self) -> str:
        """Save the current chat history to a file in the results folder"""
        if not self.chat_history:
            print("No chat history to save.")
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"results/chat_history_{timestamp}.json"
        
        session_data = {
            'session_info': {
                'start_time': self.session_start_time.isoformat(),
                'end_time': datetime.now().isoformat(),
                'total_interactions': len(self.chat_history)
            },
            'interactions': self.chat_history
        }
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n✅ Chat history saved to: {filename}")
            print(f"📊 Total interactions: {len(self.chat_history)}")
            self.logger.info(f"Chat history saved to {filename}")
            return filename
        
        except Exception as e:
            print(f"❌ Error saving chat history: {e}")
            self.logger.error(f"Error saving chat history: {e}")
            return None
    
    def execute_command(self, command: ScrapingCommand) -> tuple[List[Dict], ValidationResult]:
        """Execute a scraping command and validate the results"""
        self.logger.info(f"Executing command: {command}")
        
        if command.scraper_type == ScraperType.AMGR:
            # Set default values if not provided
            state = command.state or "Kansas"
            member = command.member or "Dwight Elmore"
            breed = command.breed or "American Red"
            
            # Execute AMGR scraping
            results = self.amgr_scraper.scrape(state=state, member=member, breed=breed)
        
        else:  # DigitalBeef
            # Set default values if not provided
            search_location = command.search_location or "United States - Kansas"
            herd_prefix = command.herd_prefix or ""
            member_id = command.member_id or ""
            name = command.name or ""
            city = command.city or ""
            
            # Execute DigitalBeef scraping
            results = self.digitalbeef_scraper.scrape(
                search_location=search_location,
                herd_prefix=herd_prefix,
                member_id=member_id,
                name=name,
                city=city
            )
        
        # Validate results
        validation = self.validate_output(results)
        
        return results, validation
    
    def interactive_mode(self):
        """Run the scraper in interactive mode with natural language processing"""
        print("\n=== AI-Enhanced Multi-Scraper ===")
        print("Choose your scraper:")
        print("1. AMGR (American Meat Goat Registry)")
        print("2. DigitalBeef (Ranch Search)")
        
        while True:
            try:
                scraper_choice = input("\nSelect scraper (1 or 2): ").strip()
                
                if scraper_choice == '1':
                    scraper_type = ScraperType.AMGR
                    print("\n=== AMGR Scraper Selected ===")
                    print("Enter natural language commands to search the AMGR database.")
                    print("Examples:")
                    print("  - 'Find breeders in Texas'")
                    print("  - 'Search for American Red goats in Kansas'")
                    print("  - 'Look for Dwight Elmore'")
                    break
                elif scraper_choice == '2':
                    scraper_type = ScraperType.DIGITALBEEF
                    print("\n=== DigitalBeef Scraper Selected ===")
                    print("Enter natural language commands to search the DigitalBeef ranch database.")
                    print("Examples:")
                    print("  - 'Find ranches in Kansas'")
                    print("  - 'Search for ranches in Michigan'")
                    print("  - 'Look for ranch with prefix ABC'")
                    break
                else:
                    print("Invalid choice. Please enter 1 or 2.")
            
            except ValueError:
                print("Invalid input. Please enter 1 or 2.")
        
        # Main interaction loop
        print("Type 'quit' to exit, 'switch' to change scraper, or 'save' to save chat history.\n")
        
        while True:
            try:
                user_input = input("Enter command: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    # Auto-save chat history on exit
                    if self.chat_history:
                        self.save_chat_history()
                    print("Goodbye!")
                    break
                
                if user_input.lower() == 'switch':
                    return self.interactive_mode()  # Restart to choose scraper
                
                if user_input.lower() == 'save':
                    self.save_chat_history()
                    continue
                
                if not user_input:
                    continue
                
                # Process the natural language command
                command = self.process_natural_language_command(user_input, scraper_type)
                
                print(f"\nInterpreted command ({scraper_type.value.upper()}):")
                if scraper_type == ScraperType.AMGR:
                    print(f"  State: {command.state}")
                    print(f"  Member: {command.member}")
                    print(f"  Breed: {command.breed}")
                else:  # DigitalBeef
                    print(f"  Location: {command.search_location}")
                    print(f"  Herd Prefix: {command.herd_prefix}")
                    print(f"  Member ID: {command.member_id}")
                    print(f"  Name: {command.name}")
                    print(f"  City: {command.city}")
                
                # Execute the command
                results, validation = self.execute_command(command)
                
                # Add to chat history
                self.add_to_chat_history(user_input, command, results, validation)
                
                # Display validation
                print(f"\n=== Validation Report ===")
                print(f"Valid: {validation.is_valid}")
                print(f"Confidence: {validation.confidence_score:.2f}")
                print(f"Data Quality: {validation.data_quality_score:.2f}")
                
                if validation.issues:
                    print("Issues:")
                    for issue in validation.issues:
                        print(f"  - {issue}")
                
                if validation.suggestions:
                    print("Suggestions:")
                    for suggestion in validation.suggestions:
                        print(f"  - {suggestion}")
                
                print("\n" + "="*50 + "\n")
                
            except KeyboardInterrupt:
                # Auto-save chat history on Ctrl+C
                if self.chat_history:
                    self.save_chat_history()
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
                self.logger.error(f"Error in interactive mode: {e}")

def main():
    # Intialize Folder
    os.makedirs('results', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    """Main function to run the AI-enhanced scraper"""
    try:
        # Initialize the AI-enhanced scraper
        scraper = AIEnhancedScraper()
        
        # Run in interactive mode
        scraper.interactive_mode()
        
    except Exception as e:
        print(f"Failed to initialize AI Enhanced Scraper: {e}")
        print("Make sure you have set the GEMINI_API_KEY environment variable.")
        print("You can get a free API key from: https://makersuite.google.com/app/apikey")

if __name__ == "__main__":
    main()