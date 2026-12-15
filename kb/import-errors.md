# Import error codes

After an import, FixFlow shows a summary and lets you download an error report (CSV) with the failed rows.

| Code | Meaning | How to fix |
|------|---------|-----------|
| E101 | A required column is missing | Add `asset_id`, `name` and `site` columns with exactly these headers |
| E102 | Duplicate `asset_id` | Check **Update existing assets** or change the ID |
| E103 | Invalid date | Use the YYYY-MM-DD format |
| E104 | Unknown site | Create the site first in **Settings → Sites**, then import again |
| E105 | File too large | Split the file into parts of up to 5,000 rows |

## Import stuck in "Processing"
Imports of 5,000 rows usually finish within 2 minutes. If the status stays "Processing" for more than 30 minutes, it is not a known user error – contact support with the import time and file name.
