# Install the PDF history update

Extract this update into the current DiplomaGenerator source folder beside main.py and replace the matching files. Restart the GUI. To use the update in the Windows EXE, run build-windows.cmd and open the new release. To carry history forward when changing installation folders, close the app and copy your existing output folder to the new location.

Open **PDF history** in the top navigation. The list shows one entry per generated batch file, newest first. Each entry has a local timestamp, filename, diploma count and links to open or download the exact saved PDF. Split exports have separate entries for first place and the other medalists. Test pages and exports with no new diplomas do not add entries.

PDFs are stored in output/pdf-history.sqlite3. On first use, existing standard batch PDFs in output are imported using their page counts and last-modified timestamps. Previously overwritten PDFs cannot be recovered. Reset printed categories allows reprints and keeps the archive. Back up the output folder with the application closed.

## Printed categories

The Printed categories panel lists each tracked age and weight combination once. Recreate PDFs reads the selected results workbook (or export.xlsx), filters to that category, and uses the current layout and combined/split mode. The recreated files are available immediately and in PDF history. Recreating preserves the printed-category list and the latest full-batch files. Remove from tracking clears that category for both combined and split exports. Archived PDFs are retained.
