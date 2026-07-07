import pandas as pd
import argparse
import logging
import sys
import os
import requests
from PIL import Image, ImageOps, ImageChops
import imagehash
from io import BytesIO
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import threading

# Setup folder paths
LOG_DIR = 'logs'
OUTPUT_DIR = os.path.join('data', 'output')

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Configure logging
log_filename = os.path.join(LOG_DIR, f"processing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler(sys.stdout)
    ]
)

# Constants for image comparison
HASH_THRESHOLD = 12 

# Global session and cache
session = requests.Session()
hash_cache = {}
cache_lock = threading.Lock()

def normalize_sku(df, column_name='SKU'):
    """Normalizes the SKU column."""
    if column_name in df.columns:
        df[column_name] = df[column_name].astype(str).str.strip()
    return df

def preprocess_image(img):
    """Normalizes image: orientation, mode, and crops whitespace."""
    try:
        # Handle orientation from EXIF
        img = ImageOps.exif_transpose(img)
        
        # Convert to RGB
        if img.mode != 'RGB':
            img = img.convert('RGB')
            
        # Optimization: Resize large images before expensive cropping
        # Most product images don't need huge resolution for hashing
        if max(img.size) > 800:
            img.thumbnail((800, 800), Image.Resampling.LANCZOS)

        # Autocrop white/solid background
        bg_color = img.getpixel((0,0))
        bg = Image.new(img.mode, img.size, bg_color)
        diff = ImageChops.difference(img, bg)
        bbox = diff.getbbox()
        if bbox:
            img = img.crop(bbox)
        
        return img
    except Exception as e:
        logging.warning(f"Preprocessing error: {e}")
        return img

def get_image_hashes(url):
    """Downloads an image, preprocesses it, and returns multiple hashes with caching."""
    if pd.isna(url) or str(url).strip() == '':
        return None, "Missing URL"
    
    url = str(url).strip()

    # Check cache
    with cache_lock:
        if url in hash_cache:
            return hash_cache[url]

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    result = (None, "Unknown error")
    for attempt in range(2):
        try:
            response = session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            img = Image.open(BytesIO(response.content))
            
            img = preprocess_image(img)
            
            hashes = {
                'phash': imagehash.phash(img),
                'dhash': imagehash.dhash(img),
                'whash': imagehash.whash(img)
            }
            result = (hashes, None)
            break
        except requests.exceptions.RequestException as e:
            if attempt == 1:
                result = (None, f"Download failed: {str(e)}")
        except Exception as e:
            result = (None, f"Invalid Image: {str(e)}")
            break
    
    # Store in cache
    with cache_lock:
        hash_cache[url] = result
    
    return result

def evaluate_row(row):
    """Business logic for robust visual image comparison."""
    walmart_url = row.get('Walmart Image Link')
    ms_url = row.get('ImageUrl')

    if pd.isna(walmart_url) or str(walmart_url).strip() == '':
        return "No", "Walmart Image URL is missing"
    if pd.isna(ms_url) or str(ms_url).strip() == '':
        return "No", "MS ImageUrl is missing"

    hashes_w, error_w = get_image_hashes(walmart_url)
    if error_w:
        return "No", f"Walmart Image Error: {error_w}"
    
    hashes_m, error_m = get_image_hashes(ms_url)
    if error_m:
        return "No", f"MS Image Error: {error_m}"

    # Calculate distances
    dist_p = hashes_w['phash'] - hashes_m['phash']
    dist_d = hashes_w['dhash'] - hashes_m['dhash']
    dist_w = hashes_w['whash'] - hashes_m['whash']
    
    weighted_dist = (dist_p * 0.5) + (dist_d * 0.3) + (dist_w * 0.2)
    confidence = max(0, 100 - (weighted_dist * 2.5))
    
    if weighted_dist <= HASH_THRESHOLD:
        return "Yes", f"Visual match (Confidence: {confidence:.1f}%)"
    else:
        return "No", f"Images are visually different (Distance Score: {weighted_dist:.1f})"

def find_file(provided_path, pattern):
    """Attempts to find the file if the provided path is incorrect."""
    if os.path.exists(provided_path):
        return provided_path
    
    search_dirs = [os.path.dirname(provided_path), 'data/input', 'input', '.']
    search_dirs = [d for d in search_dirs if d and os.path.exists(d)]
    
    for directory in search_dirs:
        for file in os.listdir(directory):
            if pattern.lower() in file.lower() and (file.endswith('.xlsx') or file.endswith('.csv')):
                return os.path.join(directory, file)
    return None

def main():
    parser = argparse.ArgumentParser(description='Image Comparison Tool - Visual Matcher')
    parser.add_argument('--walmart-file', help='Path to Walmart file')
    parser.add_argument('--ms-file', help='Path to MS file')
    parser.add_argument('--output-file', default='Visual_Comparison_Result.xlsx', help='Output filename')
    parser.add_argument('--max-workers', type=int, default=10, help='Number of parallel downloads')
    
    args = parser.parse_args()
    
    # Smart path detection for Walmart
    walmart_path = find_file(args.walmart_file if args.walmart_file else "data/input/Walmart_Image.xlsx", "walmart")
    # Smart path detection for MS
    ms_path = find_file(args.ms_file if args.ms_file else "data/input/MS.xlsx", "ms")

    if not walmart_path or not ms_path:
        logging.error("FATAL: Could not locate required input files. Please ensure files are in data/input/")
        sys.exit(1)

    output_path = os.path.join(OUTPUT_DIR, args.output_file)

    try:
        logging.info("Starting Visual Image Comparison Process")
        
        def load_file(path):
            if path.endswith('.csv'):
                return pd.read_csv(path)
            return pd.read_excel(path)

        logging.info(f"Loading Walmart data from: {walmart_path}")
        df_walmart = load_file(walmart_path)
        logging.info(f"Loading MS data from: {ms_path}")
        df_ms = load_file(ms_path)

        # Dynamic mapping for Walmart columns
        walmart_col_map = {'Walmart Image URL': 'Walmart Image Link', 'Walmart Image Link': 'Walmart Image Link'}
        for actual, target in walmart_col_map.items():
            if actual in df_walmart.columns:
                df_walmart = df_walmart.rename(columns={actual: target})
                break

        df_walmart = normalize_sku(df_walmart)
        df_ms = normalize_sku(df_ms)

        # Join
        df_result = pd.merge(
            df_walmart[['SKU', 'Walmart Image Link']], 
            df_ms[['SKU', 'ImageUrl']], 
            on='SKU', 
            how='inner'
        )

        logging.info(f"Processing {len(df_result)} SKUs for visual matching...")

        # Phase 1: Pre-fetch all unique image hashes
        unique_urls = pd.concat([df_result['Walmart Image Link'], df_result['ImageUrl']]).dropna().unique()
        logging.info(f"Detected {len(unique_urls)} unique image URLs. Pre-fetching hashes...")
        
        # Increase workers for the network-bound pre-fetch phase
        with ThreadPoolExecutor(max_workers=args.max_workers * 2) as executor:
            list(executor.map(get_image_hashes, unique_urls))

        # Phase 2: Evaluate rows (now all hashes are in cache)
        logging.info("All hashes retrieved. Evaluating similarity...")
        results = [evaluate_row(row) for _, row in df_result.iterrows()]

        df_result['Status'] = [res[0] for res in results]
        df_result['Reason'] = [res[1] for res in results]

        # Export
        output_columns = ['SKU', 'Walmart Image Link', 'ImageUrl', 'Status', 'Reason']
        df_result[output_columns].to_excel(output_path, index=False, engine='openpyxl')
        
        logging.info(f"Success! Visual comparison saved to: {output_path}")

    except Exception as e:
        logging.error(f"FATAL ERROR: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
