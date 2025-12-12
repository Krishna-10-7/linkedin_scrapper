import asyncio
import pandas as pd
from playwright.async_api import async_playwright
import os
import json
import re
import time

# Hackathon-related keywords to identify interested students
HACKATHON_KEYWORDS = [
    "hackathon", "hack", "coding competition", "codeathon",
    "developer", "programmer", "software engineer", "cs student",
    "computer science", "tech enthusiast", "full stack", "frontend",
    "backend", "machine learning", "ai", "data science", "web developer",
    "app developer", "open source", "competitive programming"
]

class LinkedInHackathonScraper:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.data = []
        self.visited_profiles = set()

    async def start(self, headless=False):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=headless)
        self.context = await self.browser.new_context(viewport={'width': 1280, 'height': 800})
        
        # Load auth state if exists
        if os.path.exists("auth.json"):
            await self.context.add_cookies(json.load(open("auth.json")))
            
        self.page = await self.context.new_page()

    async def login(self):
        await self.page.goto("https://www.linkedin.com/login")
        
        # Check if already logged in
        if "feed" in self.page.url:
            print("Already logged in.")
            return

        print("Please log in manually in the browser window.")
        try:
            await self.page.wait_for_url("**/feed/**", timeout=300000)
            print("Login successful!")
            
            # Save auth state
            cookies = await self.context.cookies()
            with open("auth.json", "w") as f:
                json.dump(cookies, f)
                
        except Exception as e:
            print(f"Login failed or timed out: {e}")

    async def search_hackathon_students(self, custom_keyword=None):
        """Search for students interested in hackathons"""
        # Default search terms for hackathon-interested students
        if custom_keyword:
            keyword = custom_keyword
        else:
            keyword = "student hackathon"
        
        search_url = f"https://www.linkedin.com/search/results/people/?keywords={keyword}&origin=SWITCH_SEARCH_VERTICAL"
        await self.page.goto(search_url)
        
        try:
            await self.page.wait_for_selector(".reusable-search__result-container", timeout=15000)
        except:
            print("No search results found or page took too long to load.")
            return False
        return True

    def is_hackathon_interested(self, headline, about=""):
        """Check if the profile indicates hackathon interest"""
        text = (headline + " " + about).lower()
        return any(keyword in text for keyword in HACKATHON_KEYWORDS)

    async def extract_contact_info(self, profile_url):
        """Visit profile and extract email and phone from Contact Info section"""
        email = ""
        phone = ""
        
        try:
            # Navigate to the profile's contact info page
            contact_url = profile_url.rstrip('/') + "/overlay/contact-info/"
            await self.page.goto(contact_url)
            await asyncio.sleep(2)
            
            # Wait for the contact info modal to load
            try:
                await self.page.wait_for_selector("section.pv-contact-info", timeout=5000)
            except:
                # Try alternative selector
                await self.page.wait_for_selector(".artdeco-modal__content", timeout=5000)
            
            # Extract email
            email_section = await self.page.query_selector("section.ci-email a")
            if email_section:
                email = await email_section.inner_text()
            else:
                # Alternative: look for mailto links
                email_links = await self.page.query_selector_all("a[href^='mailto:']")
                if email_links:
                    href = await email_links[0].get_attribute("href")
                    email = href.replace("mailto:", "") if href else ""
            
            # Extract phone
            phone_section = await self.page.query_selector("section.ci-phone span.t-14")
            if phone_section:
                phone = await phone_section.inner_text()
            else:
                # Alternative: look for tel links
                phone_links = await self.page.query_selector_all("a[href^='tel:']")
                if phone_links:
                    href = await phone_links[0].get_attribute("href")
                    phone = href.replace("tel:", "") if href else ""
                else:
                    # Try to find phone number pattern in the modal content
                    content = await self.page.content()
                    phone_match = re.search(r'[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}', content)
                    if phone_match:
                        phone = phone_match.group()
            
            # Close modal if open
            close_btn = await self.page.query_selector("button[aria-label='Dismiss']")
            if close_btn:
                await close_btn.click()
                await asyncio.sleep(0.5)
                
        except Exception as e:
            print(f"Could not extract contact info: {e}")
        
        return email.strip(), phone.strip()

    async def scrape_profile_details(self, profile_url):
        """Visit a profile and scrape detailed information including contact info"""
        try:
            await self.page.goto(profile_url)
            await asyncio.sleep(2)
            
            # Extract name
            name = ""
            name_el = await self.page.query_selector("h1.text-heading-xlarge")
            if name_el:
                name = await name_el.inner_text()
            
            # Extract headline
            headline = ""
            headline_el = await self.page.query_selector("div.text-body-medium")
            if headline_el:
                headline = await headline_el.inner_text()
            
            # Extract location
            location = ""
            location_el = await self.page.query_selector("span.text-body-small.inline")
            if location_el:
                location = await location_el.inner_text()
            
            # Extract About section
            about = ""
            about_section = await self.page.query_selector("section.pv-about-section")
            if about_section:
                about_text = await about_section.query_selector("span[aria-hidden='true']")
                if about_text:
                    about = await about_text.inner_text()
            
            # Extract email and phone
            email, phone = await self.extract_contact_info(profile_url)
            
            return {
                "Name": name.strip(),
                "Headline": headline.strip(),
                "Location": location.strip(),
                "About": about.strip()[:200] if about else "",  # Truncate about
                "Email": email,
                "Phone": phone,
                "Profile URL": profile_url.split("?")[0]
            }
            
        except Exception as e:
            print(f"Error scraping profile {profile_url}: {e}")
            return None

    async def scrape_search_results(self, max_pages=3, extract_contact=True):
        """Scrape search results and optionally visit each profile for contact info"""
        profile_urls = []
        
        for page_num in range(1, max_pages + 1):
            print(f"\nScraping search page {page_num}...")
            
            # Scroll to load all results
            for _ in range(5):
                await self.page.mouse.wheel(0, 1000)
                await asyncio.sleep(1)
            
            results = await self.page.query_selector_all(".reusable-search__result-container")
            print(f"Found {len(results)} results on page {page_num}")
            
            for result in results:
                try:
                    name_el = await result.query_selector(".entity-result__title-text a")
                    if not name_el:
                        continue
                        
                    profile_url = await name_el.get_attribute("href")
                    if profile_url:
                        profile_url = profile_url.split("?")[0]
                        if profile_url not in self.visited_profiles:
                            profile_urls.append(profile_url)
                            self.visited_profiles.add(profile_url)
                            
                except Exception as e:
                    print(f"Error extracting profile URL: {e}")

            # Next page
            if page_num < max_pages:
                next_button = await self.page.query_selector("button[aria-label='Next']")
                if next_button and await next_button.is_enabled():
                    await next_button.click()
                    await asyncio.sleep(3)
                else:
                    print("No more pages available.")
                    break
        
        print(f"\nCollected {len(profile_urls)} unique profile URLs")
        
        # Visit each profile to extract detailed info and contact
        if extract_contact:
            print("\nExtracting contact information from profiles...")
            for i, url in enumerate(profile_urls, 1):
                print(f"Processing profile {i}/{len(profile_urls)}: {url}")
                profile_data = await self.scrape_profile_details(url)
                
                if profile_data:
                    # Check if person seems interested in hackathons
                    if self.is_hackathon_interested(profile_data.get("Headline", ""), 
                                                     profile_data.get("About", "")):
                        profile_data["Hackathon Interest"] = "Yes"
                    else:
                        profile_data["Hackathon Interest"] = "Possible"
                    
                    self.data.append(profile_data)
                    
                # Rate limiting - be respectful
                await asyncio.sleep(3)
        else:
            # Just save URLs without visiting
            for url in profile_urls:
                self.data.append({"Profile URL": url})

    async def save_data(self, filename="hackathon_candidates.csv"):
        """Save scraped data to CSV"""
        if not self.data:
            print("No data to save.")
            return
            
        df = pd.DataFrame(self.data)
        
        # Reorder columns
        columns_order = ["Name", "Email", "Phone", "Headline", "Location", 
                        "Hackathon Interest", "About", "Profile URL"]
        columns_present = [col for col in columns_order if col in df.columns]
        df = df[columns_present]
        
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\nSaved {len(self.data)} profiles to {filename}")
        
        # Summary
        if "Email" in df.columns:
            with_email = df[df["Email"] != ""].shape[0]
            print(f"Profiles with email: {with_email}")
        if "Phone" in df.columns:
            with_phone = df[df["Phone"] != ""].shape[0]
            print(f"Profiles with phone: {with_phone}")

    async def close(self):
        await self.browser.close()
        await self.playwright.stop()


async def main():
    print("="*50)
    print("LinkedIn Hackathon Student Scraper")
    print("="*50)
    print("\nThis tool finds students interested in hackathons")
    print("and extracts their contact information.\n")
    
    scraper = LinkedInHackathonScraper()
    await scraper.start(headless=False)
    
    await scraper.login()
    
    print("\nSuggested search keywords for hackathon participants:")
    print("  - 'student hackathon'")
    print("  - 'computer science student'")
    print("  - 'software developer student'")
    print("  - 'tech enthusiast student'")
    print("  - 'coding competition'")
    
    keyword = input("\nEnter search keyword (or press Enter for 'student hackathon'): ").strip()
    if not keyword:
        keyword = "student hackathon"
    
    success = await scraper.search_hackathon_students(keyword)
    
    if success:
        max_pages = input("How many pages to scrape? (default: 2): ").strip()
        max_pages = int(max_pages) if max_pages.isdigit() else 2
        
        extract_contact = input("Extract contact info from each profile? (y/n, default: y): ").strip().lower()
        extract_contact = extract_contact != 'n'
        
        await scraper.scrape_search_results(max_pages=max_pages, extract_contact=extract_contact)
        
        filename = input("Output filename (default: hackathon_candidates.csv): ").strip()
        if not filename:
            filename = "hackathon_candidates.csv"
        if not filename.endswith('.csv'):
            filename += '.csv'
            
        await scraper.save_data(filename)
    
    await scraper.close()
    print("\nDone!")


if __name__ == "__main__":
    asyncio.run(main())
