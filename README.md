# AI-Enhanced Multi-Platform Scraper System

A sophisticated web scraping system that combines multiple scrapers (AMGR and DigitalBeef) with AI-powered natural language processing for intelligent data extraction and validation.

## Table of Contents

- [Introduction](#introduction)
- [AI Features](#ai-features)
- [Test Validation System](#test-validation-system)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Usage](#usage)

## Introduction

This project implements a multi-platform web scraper system that combines the power of multiple scrapers (AMGR and DigitalBeef) with AI-enhanced natural language processing. The system allows users to extract data from these platforms using simple, natural language commands.

## AI Features

### Natural Language Processing

- Command interpretation using Google Gemini AI
- Context-aware parameter extraction
- Intelligent scraper selection
- Fallback parsing for edge cases

### Data Validation

- Confidence scoring
- Completeness assessment
- Quality metrics
- Improvement suggestions

### Chat History

- Automatic session tracking
- Structured JSON logging
- Manual and auto-save options
- Interaction replay capability

## Test Validation System

### Overview

The `test_scraper_validation.py` module provides comprehensive testing capabilities for the AI-enhanced scraper system, ensuring reliability and accuracy across various scenarios.

### Test Categories

#### Functional Tests

1. **Basic AMGR Search**: Tests member search functionality
2. **DigitalBeef Location Search**: Validates location-based searches
3. **Scraper Switching**: Tests dynamic scraper selection
4. **Complex Multi-Parameter Search**: Validates complex command parsing
5. **Non-US Location Handling**: Tests geographical scope validation

#### Error Handling Tests

1. **Ambiguous Command Handling**: Tests response to unclear commands
2. **Wrong Location Handling**: Validates invalid location detection
3. **Wrong State/Location Combination**: Tests geographical mismatch detection

## System Architecture

```
main-folder/
├── ai_enhanced_scraper.py # Main orchestrator with AI integration
├── amgr_scraper.py # AMGR platform scraper
├── digitalbeef_scraper.py # DigitalBeef platform scraper
├── test_scraper_validation.py # Test validation system
├── requirements.txt # Python dependencies
├── logs/ # Application logs
└── results/ # Scraping results and chat history
```

## Installation

### Prerequisites

- Python 3.12.11
- Google Gemini API key

### Setup

1. **Clone project**

2. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   Create a `.env` file or set environment variables:
   ```bash
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

## Usage

### AI-Enhanced Scraper (Recommended)

**Interactive Mode**:

```bash
python ai_enhanced_scraper.py
```

### Individual Scrapers

**AMGR Scraper**:

```bash
python amgr_scraper.py
```

**DigitalBeef Scraper**:

```bash
python digitalbeef_scraper.py
```

### Test System

**Run Comprehensive Tests**:

```bash
python test_scraper_validation.py
```

### Example Commands

The AI system understands natural language commands:

- `"Look for Dwight Elmore"`
- `"Search for ranches in Alabama"`
- `"Find members in Texas state"`
- `"Switch"`
- `"Exit"`

## System Flow

### Command Processing Flow

```
User Input → AI Processing → Command Interpretation → Scraper Selection → Data Extraction → Validation → Results Display
```

### Detailed Workflow

1. **Input Reception**: User provides natural language command
2. **AI Processing**: Gemini AI interprets the command and extracts:
   - Action type (search, location, etc.)
   - Target platform (AMGR/DigitalBeef)
   - Search parameters (name, state, etc.)
3. **Command Validation**: System validates the interpreted command
4. **Scraper Execution**: Appropriate scraper performs the web scraping
5. **Data Validation**: Multi-level validation of extracted data
6. **Results Processing**: Format and display results
7. **History Logging**: Save interaction to chat history
