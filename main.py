import os
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from urllib.parse import urljoin
import urllib3

# Suppress InsecureRequestWarning for cleaner output
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuration
BASE_URL = "https://gstcouncil.gov.in/cgst-circulars"
DOMAIN = "https://gstcouncil.gov.in"
DOWNLOAD_DIR = "ComplyFlow_Data/Circulars"
METADATA_FILE = "ComplyFlow_Data/circulars_metadata.csv"

# Ensure the download directory exists
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

def scrape_gst_circulars(max_pages=2):
    all_metadata = []
    
    for page in range(0, max_pages):
        # Handle pagination
        url = f"{BASE_URL}?page={page}" if page > 0 else BASE_URL
        print(f"--- Scraping Page {page} ---")
        
        try:
            response = requests.get(url, verify=False, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find the table rows containing legal data
            table = soup.find('table')
            if not table:
                print("Table not found on this page.")
                break
            
            rows = table.find_all('tr')[1:] # Skip header
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) < 4: continue
                
                # Extract Metadata for Filtered Vector Search
                circ_no = cols[1].text.strip()
                subject = cols[4].text.strip()
                date_str = cols[3].text.strip()
                
                # Extract relative link and convert to absolute URL
                relative_pdf_link = cols[2].find('a')['href']
                pdf_link = urljoin(DOMAIN, relative_pdf_link)
                
                # Standardize filename for the ingestion pipeline
                clean_name = circ_no.replace("/", "_").replace(" ", "_") + ".pdf"
                file_path = os.path.join(DOWNLOAD_DIR, clean_name)
                
                # Download the PDF
                print(f"Downloading {circ_no}...")
                try:
                    pdf_res = requests.get(pdf_link, verify=False, timeout=20)
                    with open(file_path, 'wb') as f:
                        f.write(pdf_res.content)
                    
                    # Store metadata for RAG structure
                    all_metadata.append({
                        "circular_no": circ_no,
                        "date": date_str,
                        "subject": subject,
                        "local_path": file_path,
                        "source_url": pdf_link,
                        "act_name": "CGST" # Tagging for metadata search
                    })
                except Exception as e:
                    print(f"Failed to download {circ_no}: {e}")
                
                time.sleep(1) # Delay to maintain system governance

        except Exception as e:
            print(f"Error accessing {url}: {e}")
            break

    # Save metadata for the RAG Ingestion Pipeline
    if all_metadata:
        df = pd.DataFrame(all_metadata)
        df.to_csv(METADATA_FILE, index=False)
        print(f"\nSuccess! {len(all_metadata)} circulars saved to '{DOWNLOAD_DIR}'.")
        print(f"Metadata saved to '{METADATA_FILE}'.")
    else:
        print("No data collected.")

if __name__ == "__main__":
    scrape_gst_circulars()