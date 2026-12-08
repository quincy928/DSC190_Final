# athlete-onboard
`onboard` turns a messy roster CSV from a college coach into upload-ready files for creating athlete accounts in Teamworks AMS. It fixes misspelled sports, inconsistent sex values, mixed date formats, bad emails, stray whitespace and duplicate rows, which staff otherwise correct by hand. It logs every change and drafts a reply asking the coach for whatever is still missing.
## Usage
Install it into a uv project:

```
uv add "git+https://github.com/quincy928/DSC190_Final.git"
```

Clean a roster. To try it on the sample roster, clone this repo and run:

```
uv run onboard clean examples/roster.csv --out out/
```

```
Athletes processed:             15
Changes made:                   45
Athletes with missing fields:    2
Duplicates removed:              2
Flagged for review:              1
Fill in missing fields and check flagged rows before uploading ams_import.csv.
Wrote 4 files to out
```

This writes four files to `out/`:

- `cleaned_roster.csv`: the cleaned data
- `ams_import.csv`: the AMS import file, with a username and temporary password for each athlete
- `changes.csv`: every edit and flag, with the original value and the reason
- `email_draft.txt`: a reply to the coach

An excerpt of `changes.csv` (`row` is the row number in the coach's spreadsheet):

```
row,athlete,field,before,after,reason
2,Tyler Brooks,dob,3/4/2006,2006-03-04,standardized date (read as month/day/year)
2,Tyler Brooks,sport,basball,Baseball,matched sport name
16,Liam Walsh,sport,Ultimate Frisbee,Ultimate Frisbee,unrecognized sport
```

Use your own list of sports, a text file with one sport per line, instead of the built-in one:

```
uv run onboard clean roster.csv --out out/ --sports my_sports.txt
```

See all options:

```
uv run onboard clean --help
```
