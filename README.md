# DiplomaGenerator

Generate text-only diplomas from a Czech Judo Portal results export. The browser editor lets you position the text over a scan or PDF of your preprinted paper. All processing runs on your computer.

## Install

Extract the entire ZIP, keeping the assets folder beside main.py. Open a terminal in the project folder. Use Python 3.10 or newer.

    python -m venv .venv

Activate the environment with `.venv\Scripts\activate.bat` in Windows Command Prompt, or `source .venv/bin/activate` on macOS/Linux. Then run:

    python -m pip install -r requirements.txt

The editor and PDFs use arialbd.ttf if you supply it beside main.py. Otherwise they use the bundled Liberation Sans Bold. Its license is in assets/Liberation-LICENSE.txt.

## Set up your paper

1. Put your guide in the project folder as **diploma_template.pdf**. Start the editor:

       python main.py --edit-layout

2. Your browser opens a local address. If necessary, copy the URL printed in the terminal. Keep the terminal running while editing. The first visible PDF page supplies the guide, dimensions and orientation, including PDF page rotation. Other pages are ignored.
3. Choose **Standard** or **Winner only**. Drag the sample text or select a field and enter its coordinates. X is the alignment anchor in millimeters from the left edge. Y is the text baseline in millimeters from the top. Change font size in points, alignment or visibility for each field. Select a hidden field from the dropdown to show it again. The green dot marks the selected anchor.
   Select **Placement** and check **Print placement number only (1, 2, 3)** to print a bare rank such as **2**. The default prints **2. místo**. Each preset saves its own choice.
4. **Download test PDF** uses the current preset and unsaved settings. **Save layout** saves both presets and paper dimensions in layout.json beside main.py. To reopen them, run the same command. Stop the editor with Ctrl+C.

With no template or saved settings the original A4 positions are used. Winner only starts with the name 25 mm lower and placement hidden. If the guide size changes, anchors are mapped proportionally onto the new paper and font sizes stay in points. Restart the editor after changing the guide or font. Without a guide, a saved layout keeps its saved dimensions.

## Test print

Open the downloaded test PDF in a PDF viewer. Choose the paper size shown in the editor, match the orientation and select **Actual size** or **100%**. Disable Fit, Shrink, Scale to printable area and automatic enlargement in the printer driver. Print on plain paper first and hold the sheet against a blank diploma to check alignment. Long names extend from their alignment anchor at the chosen font size. Reduce the name size if needed. Only visible text is printed. The template and green anchor are preview aids.

## Batch export

Put **export.xlsx** from the Czech Judo Portal beside main.py. Run:

    python main.py

Choose **1** for separate files. First-place competitors use Winner only in output/print_names_first.pdf. Second- and third-place competitors use Standard in output/print_names_rest.pdf. Choose **2** for output/print_names.pdf with Standard applied to every medalist. Print the PDFs using the same printer settings as the test page.

For partial results, the existing printed_categories.json tracker skips previously exported categories. Run from the same working directory each time. The tracker records categories when the PDFs are generated, so print or archive each batch before running again; output filenames are reused. Combined and split runs share tracking entries. To intentionally regenerate everything, or before a new competition, remove printed_categories.json from the working directory. Keep layout.json to reuse the design.
