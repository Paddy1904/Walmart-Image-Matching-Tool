# Image Comparison Tool

Automated data-validation utility designed to reconcile product image assets between Walmart inventory exports and the Master System (MS) catalog.

## Setup

1. **Create Virtual Environment:**
   ```powershell
   python -m venv venv
   ```

2. **Activate Virtual Environment:**
   ```powershell
   .\venv\Scripts\activate
   ```

3. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

## Usage

Place your input files in `data/input/` and run the calculator:

```powershell
python run_calculator.py --walmart-file data/input/walmart_inventory.xlsx --ms-file data/input/ms_catalog.xlsx
```

The result will be saved in `data/output/Image_Comparison_Result.xlsx`.

## Project Structure

- `data/input/`: Source Excel/CSV files.
- `data/output/`: Generated reconciliation reports.
- `logs/`: Application processing logs.
- `run_calculator.py`: Main execution script.
- `logic.md`: Detailed business logic documentation.
- `architecture.md`: System architecture and data flow.
