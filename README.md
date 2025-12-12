# LinkedIn Hackathon Student Scraper

A tool to find students interested in hackathons and extract their contact information (email & phone) from LinkedIn.

## Features

- Search for students interested in hackathons using customizable keywords
- Visit individual profiles to extract contact information (email, phone)
- Automatically identify hackathon-interested candidates based on their headline and about section
- Rate limiting to avoid detection
- Session persistence (login once, reuse session)

## Prerequisites

- Python 3.7+
- A LinkedIn account

## Setup

1.  Clone the repository or download the files.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    playwright install
    ```

## Usage

1.  Run the scraper:
    ```bash
    python scraper.py
    ```
2.  **First Run (Login)**:
    - The browser will open.
    - Log in to your LinkedIn account manually.
    - The script will detect the login and save your session to `auth.json`.
3.  **Subsequent Runs**:
    - The script will auto-login using the saved session.
4.  **Search**:
    - Enter a search keyword when prompted. Suggested keywords:
      - `student hackathon`
      - `computer science student`
      - `software developer student`
      - `tech enthusiast student`
      - `coding competition`
5.  **Options**:
    - Choose how many pages to scrape
    - Choose whether to extract contact info (visits each profile)
6.  **Results**:
    - Data will be saved to `hackathon_candidates.csv` with columns:
      - Name, Email, Phone, Headline, Location, Hackathon Interest, About, Profile URL

## Output

The CSV output includes:
- **Name**: Profile name
- **Email**: Email address (if available in Contact Info)
- **Phone**: Phone number (if available in Contact Info)
- **Headline**: LinkedIn headline
- **Location**: Profile location
- **Hackathon Interest**: "Yes" or "Possible" based on keyword matching
- **About**: First 200 chars of the About section
- **Profile URL**: Direct link to the profile

## Important Notes

- **Contact info availability**: Email and phone are only visible if the user has made them public or you're connected with them.
- **Rate limiting**: The script includes delays between requests to avoid detection.
- **Session expiry**: If your session expires, delete `auth.json` and log in again.

## Warning

**Use Responsibly**: Scraping LinkedIn violates their Terms of Service. Use this tool at your own risk. Do not scrape excessively or you may get banned.
