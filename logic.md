# Business Logic & Visual Matching Definitions

The tool evaluates every joined record using **Perceptual Hashing (pHash)** to determine if images are visually identical, even when hosted on different servers or in different formats.

## State Definitions

| State | Condition | Status | Reason |
|-------|-----------|--------|--------|
| **State A** | Walmart Image Link is NaN or Empty | No | Walmart Image URL is missing |
| **State B** | MS ImageUrl is NaN or Empty | No | MS ImageUrl is missing |
| **Visual Match** | Hamming Distance ≤ 8 | Yes | Visual match (Confidence %) |
| **Visual Mismatch** | Hamming Distance > 8 | No | Images are visually different |
| **Processing Error** | Download failure or corrupt file | No | [Source] Image Error: [Details] |

## Technical Implementation
- **Perceptual Hashing:** Uses `imagehash.phash()` to create a structural fingerprint of each image.
- **Hamming Distance:** Measures how many bits differ between two hashes. A distance of 0-8 is considered a match.
- **Parallel Processing:** Uses a `ThreadPoolExecutor` to handle multiple image downloads concurrently.
