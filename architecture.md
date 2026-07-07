# System Architecture & Data Flow

## 1. Overview
The system operates as a single-process pipeline processing file-based inputs into a structured analytics report. It is designed for consistency, handling common data discrepancies like whitespace and type mismatches.

## 2. Components

### Data Ingestion
- Supports `.xlsx` (Excel) and `.csv` formats.
- Uses `pandas` for high-performance reading and initial data structuring.

### Normalization Engine
- **SKU Sanitization:** Strips leading/trailing whitespace and ensures all keys are treated as strings.

### Visual Comparison Engine
- **Parallel Downloader:** Uses `requests` and `ThreadPoolExecutor` to fetch images from URLs concurrently.
- **Hashing Module:** Uses `Pillow` and `imagehash` (pHash) to generate perceptual hashes of images.
- **Comparison Logic:** Calculates the Hamming distance between hashes to determine visual similarity.

## 3. Data Flow Diagram
`[Input Files]` -> `[Normalization]` -> `[Inner Join]` -> `[Parallel Download]` -> `[Visual Hashing]` -> `[State Evaluation]` -> `[Excel Export]`
