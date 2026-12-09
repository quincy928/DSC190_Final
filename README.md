# athlete-onboard

`onboard` turns a messy roster CSV from a college coach into an upload-ready import file for Teamworks AMS. It cleans up names, emails, dates and phone numbers, matches whatever the coach typed for a team ("MBB", "bball w", "basball") to the right AMS group, and fills in that group's roles. Rows that can't be uploaded go to a review list, and it drafts an email asking the coach for whatever is missing.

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
Rows in:              29
Duplicates removed:    2
Uploadable:           12
Errors:               16
Warnings:              9
Fixes:                79
Files written to out
```

The roster needs first name, last name, email, sex and group (or sport) for each athlete. Date of birth and phone number are optional. The command writes these files to `out/`:

- `cleaned.csv`: the rows that are ready to upload, with AMS groups and roles
- `needs_review.csv`: the original rows that have errors, and what the errors are
- `issues.csv`: every error, warning and fix, with a suggested fix for each error and warning
- `coach_message.txt`: an email to the coach

An excerpt of `issues.csv` (`row` is the row number in the coach's spreadsheet):

```
row,athlete,field,level,message,suggested_fix
2,Tyler Brooks,Group,FIX,"Changed ""MBB"" to ""Men's Basketball_Current""",
12,Ethan McDonald,Group,WARNING,"""basball"" is not a known name, best guess is Baseball_Current (93% match)",Ask the coach to confirm Baseball
23,Ben Foster,Email Address,ERROR,Email is blank,Ask the coach for the athlete's email
```

Sign the coach email with a different name (the default is Carter):

```
uv run onboard clean roster.csv --out out/ --sender "Pat"
```

See all options:

```
uv run onboard clean --help
```
