# DiplomaGenerator

Generate text-only diplomas from a Czech Judo Portal results export. The browser editor lets you position the text over a scan or PDF of your preprinted paper. All processing runs on your computer.

## Windows shortcuts and portable build

Use an x64 Python installation on Windows. Setup reuses a working project environment. When creating one, it tries Python 3.13 first, then the default Python 3 from the Windows launcher, then the `python` command on PATH. Extract this source ZIP into your repository root. The three command files work from a double-click or from Command Prompt.

| Script | Purpose |
| --- | --- |
| `setup-windows.cmd` | Creates the local virtual environment and installs the project dependencies. Run again after requirements change. |
| `start-windows.cmd` | Opens the browser GUI from source. Runs setup first if the environment is missing. |
| `build-windows.cmd` | Runs setup, installs PyInstaller, builds the Windows GUI executable and creates the distribution ZIP. |

The completed build is **release/DiplomaGenerator-Windows-x64.zip**. Extract that ZIP into a writable folder, open **DiplomaGenerator.exe**, and select **Quit application** when finished. The distribution includes Python. The running app writes its URL to DiplomaGenerator.log.

Each build replaces the generated application in dist/DiplomaGenerator and refreshes the release ZIP. Keep tournament data in a separate extracted copy. Git tracks the command files, launcher.py and assets. The supplied .gitignore excludes build products and local tournament files.

## Install from Python source

Extract the entire ZIP, keeping the assets folder beside main.py. Open a terminal in the project folder. Use Python 3.10 or newer.

    python -m venv .venv

Activate the environment with `.venv\Scripts\activate.bat` in Windows Command Prompt, or `source .venv/bin/activate` on macOS/Linux. Then run:

    python -m pip install -r requirements.txt

The editor and PDFs use arialbd.ttf if you supply it beside main.py. Otherwise they use the bundled Liberation Sans Bold. Its license is in assets/Liberation-LICENSE.txt.

## Set up your paper

1. Open the browser workspace (the original --edit-layout flag also works):

       python main.py --gui

2. Your browser opens a local address. If necessary, copy the URL printed in the terminal. Keep the terminal running. Use **Choose template PDF** to replace the project guide, or place diploma_template.pdf beside main.py. Save pending edits before changing paper. The first visible PDF page supplies the guide, dimensions and orientation, including PDF page rotation. Other pages are ignored.
3. Choose **Standard** or **Winner only**. Drag the sample text or select a field and enter its coordinates. X is the alignment anchor in millimeters from the left edge. Y is the text baseline in millimeters from the top. Use the checkboxes or Shift-click in the preview to select several fields. Dragging or editing X and Y moves them together while preserving their spacing. The font dropdown, font size and alignment apply to the selection, as does visibility for fields other than Date, which has its own control. **Link height** aligns the selection to the active field and keeps their Y coordinates together in that preset. **Unlink selected** releases the selected fields. The green dot marks the active anchor. Drag the corner handle on visible text to scale all selected font sizes proportionally.
   Select **Placement** and check **Omit “místo” (1., 2., 3.)** to print a rank such as **2.**. The default prints **2. místo**. Each preset saves its own choice.
   Check **Include date on all diplomas** to print the tournament date in both presets. The calendar defaults to today. Choose another day to fix the tournament date, or click **Use today** for the current date at print time. Select **Date** to position and style it separately in each preset. Dates print in Czech numeric form, for example **7. 3. 2027**.
4. **Download test PDF** uses the current preset and unsaved settings. **Save layout** saves both presets and paper dimensions in layout.json beside main.py. To reopen them, run the same command. Stop the editor with **Quit application** or Ctrl+C.

With no template or saved settings the original A4 positions are used. Winner only starts with the name 25 mm lower and placement hidden. If the guide size changes, anchors are mapped proportionally onto the new paper and font sizes stay in points. Restart the editor after changing the guide or font. Without a guide, a saved layout keeps its saved dimensions.

## Test print

Open the downloaded test PDF in a PDF viewer. Choose the paper size shown in the editor, match the orientation and select **Actual size** or **100%**. Disable Fit, Shrink, Scale to printable area and automatic enlargement in the printer driver. Print on plain paper first and hold the sheet against a blank diploma to check alignment. Long names extend from their alignment anchor at the chosen font size. Reduce the name size if needed. Only visible text is printed. The template and green anchor are preview aids.

## Batch export in the browser

Select **Batch export** at the top. Choose a results workbook or use export.xlsx already beside main.py. A chosen workbook is used for that export only. Choose combined or split output, review the workbook categories, and click **Generate diplomas**. Categories with pending diplomas in the selected mode start checked. Check a printed category to reprint it, or use **Select all** to regenerate every category. Click **Refresh workbook** after changing the local export.xlsx. Both presets use their current settings, including unsaved edits. The page reports the number of medalists and new diplomas. Use **Open / print** or **Download PDF** for each generated file. Copies are also saved in output/. Print at Actual size (100%).

For subsequent partial results, keep the history. To start a new tournament or intentionally reprint every category, click **Clear export history…** and confirm. This preserves the layout and generated PDFs. An export with no new medalists leaves earlier PDFs intact.

## Batch export in the terminal

Put **export.xlsx** from the Czech Judo Portal beside main.py. Run:

    python main.py

Choose **1** for separate files. First-place competitors use Winner only in output/print_names_first.pdf. Second- and third-place competitors use Standard in output/print_names_rest.pdf. Choose **2** for output/print_names.pdf with Standard applied to every medalist. Print the PDFs using the same printer settings as the test page.

For partial results, the existing printed_categories.json tracker skips previously exported categories. Run from the same working directory each time. The tracker records categories when the PDFs are generated, so print or archive each batch before running again; output filenames are reused. Combined and split runs share tracking entries. To intentionally regenerate everything, or before a new competition, remove printed_categories.json from the working directory. Keep layout.json to reuse the design.
