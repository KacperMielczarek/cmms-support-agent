# Importing assets from CSV

You can import assets in bulk in **Assets → Import → Upload CSV**.

## File requirements
- Format: CSV, **UTF-8 encoding**, comma or semicolon as separator.
- Maximum **5,000 rows** per file. Split bigger files into several imports.
- Required columns: `asset_id`, `name`, `site`.
- Optional columns: `location`, `manufacturer`, `model`, `serial_number`, `install_date`, `criticality`.
- Dates must use the **YYYY-MM-DD** format (for example 2024-03-15).

## Polish or special characters look broken
If letters like "ą", "ł" or "ü" show up as strange symbols, the file was not saved as UTF-8. In Excel use **Save As → CSV UTF-8 (Comma delimited)**.

## Updating existing assets
If an `asset_id` already exists, the import updates that asset instead of creating a duplicate, when the option **Update existing assets** is checked. Otherwise the row fails with error E102 (see [kb/import-errors.md]).
