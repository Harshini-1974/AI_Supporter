import re
from typing import List
import io
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time


# ─── TEXT EXTRACTION ─────────────────────────────────────────────────────────

def extract_text_from_txt(content: bytes) -> str:
    return content.decode("utf-8", errors="ignore")


def extract_text_from_pdf(content: bytes) -> str:
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        raise ValueError(f"Failed to parse PDF: {str(e)}")


# ─── CHUNKING ────────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    # Clean text
    text = re.sub(r'\s+', ' ', text).strip()

    if not text:
        return []

    words = text.split()
    chunks = []

    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk.strip())

    return chunks


# ─── FILE PROCESSING ─────────────────────────────────────────────────────────

def process_file(filename: str, content: bytes) -> List[str]:
    filename_lower = filename.lower()

    if filename_lower.endswith(".txt"):
        text = extract_text_from_txt(content)
    elif filename_lower.endswith(".pdf"):
        text = extract_text_from_pdf(content)
    else:
        raise ValueError("Unsupported file type. Only PDF and TXT are supported.")

    chunks = chunk_text(text)

    if not chunks:
        raise ValueError("No text content found in the file.")

    return chunks


# ─── WEB SCRAPING ────────────────────────────────────────────────────────────

def scrape_single_page(url: str) -> str:
    """Scrape text content from a single URL."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header", "meta"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        return text
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return ""


def scrape_website(base_url: str, max_pages: int = 15) -> str:
    """Crawl a website and scrape text from multiple internal pages."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    visited = set()
    to_visit = [base_url]
    all_text = ""

    while to_visit and len(visited) < max_pages:
        url = to_visit.pop(0)
        if url in visited:
            continue

        print(f"Scraping: {url}")
        text = scrape_single_page(url)
        all_text += f"\n\n--- Page: {url} ---\n\n{text}"
        visited.add(url)

        try:
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            for link in soup.find_all("a", href=True):
                full_url = urljoin(base_url, link["href"])
                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                    if full_url not in visited:
                        to_visit.append(full_url)
        except:
            pass

        time.sleep(1)

    return all_text


def process_url(url: str, crawl: bool = False) -> List[str]:
    """Scrape a website URL and return text chunks."""
    if crawl:
        text = scrape_website(url, max_pages=15)
    else:
        text = scrape_single_page(url)

    if not text.strip():
        raise ValueError("No content could be scraped from the URL.")

    chunks = chunk_text(text)

    if not chunks:
        raise ValueError("No chunks could be created from the scraped content.")

    return chunks