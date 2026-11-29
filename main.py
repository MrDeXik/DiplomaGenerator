from data_parser import parse_data
from printer import export_batch
import argparse
import sys
from layout import BASE as BASE_DIR, load_layout

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate judo diplomas or edit their layout.")
    parser.add_argument("--edit-layout", "--gui", action="store_true", help="open the local layout editor")
    if parser.parse_args().edit_layout:
        from editor import run
        try:
            run()
        except Exception as exc:
            sys.exit(f"Could not open layout editor: {exc}")
        sys.exit(0)

    source_file = BASE_DIR / "export.xlsx"
    output_dir = BASE_DIR / "output"
    output_dir.mkdir(exist_ok=True)

    try:
        df = parse_data(source_file)
        print(f"Found {len(df)} competitors in total.")
    except Exception as e:
        print(f"Error occurred while parsing data: {e}")
        input("Press Enter to exit...")
        sys.exit(1)

    print("Select export mode:")
    print("  [1] Separate files (1st place vs. rest)")
    print("  [2] Single combined file (all together)")

    mode = input("Enter your choice (1 or 2): ").strip()

    try:
        layout, _ = load_layout()
        if mode not in ["1", "2"]:
            raise ValueError("Invalid mode selected. Please choose either 1 or 2.")

        files = export_batch(df, {"1": "split", "2": "combined"}[mode], layout)
        for item in files:
            print(f"Generated {output_dir / item['name']} ({item['count']} diplomas).")
        if not files:
            print("No new diplomas to generate.")
    except Exception as e:
        print(f"Error occurred while printing data: {e}")
        input("Press Enter to exit...")
        sys.exit(1)    

    input("Press Enter to exit...")