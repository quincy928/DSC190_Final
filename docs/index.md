# athlete-onboard

`onboard` is a command-line tool that turns a messy roster from a coach into clean, upload-ready files for creating athlete accounts.

[View the code on GitHub](https://github.com/quincy928/DSC190_Final)

## The problem

At UCSD Athletics, every new athlete needs accounts on several platforms. The information for those accounts comes from rosters that coaches put together, and no two look alike. Sports are misspelled ("basball"), sex is written as M, m, male or Male, dates come in several formats, emails are missing or invalid, and some athletes are listed twice.

Someone has to fix all of that by hand before creating accounts, then write back to the coach about what is missing. `onboard` does the cleanup in one command, keeps a record of every change and drafts the email.

## Install

You need [uv](https://docs.astral.sh/uv/). Inside a uv project, run:

```
uv add "git+https://github.com/quincy928/DSC190_Final.git"
```

## Use

```
uv run onboard clean roster.csv --out out/
```

The roster needs first name and last name columns. Sex, date of birth, email and sport are read too, and common header variations such as "Gender" or "Birthday" work.

| File in `out/` | What it contains |
| --- | --- |
| `cleaned_roster.csv` | The cleaned roster |
| `ams_import.csv` | Teamworks AMS import file, with usernames and temporary passwords |
| `changes.csv` | Every edit and flag, with the original value and the reason |
| `email_draft.txt` | A reply to send the coach |

To use your own list of sports, add `--sports my_sports.txt`, with one sport per line.

The tool does not guess silently. A sport it can't match confidently stays as written and is flagged. An invalid email or unreadable date is left blank, with the original kept in `changes.csv`. Numeric dates are read as month/day/year.

## Example

The repo includes a [sample roster](https://github.com/quincy928/DSC190_Final/blob/main/examples/roster.csv) of made-up athletes. It starts like this:

```
First Name,Last Name,Sex,DOB,Email,Sport
Tyler,Brooks,M,3/4/2006,tbrooks@example.edu,basball
  Maya ,Chen,f,2006-03-04,mchen@example.edu,womens bball
MARCUS,RIVERA,Male,03-04-06,mrivera@example.edu,Mens soccer
Jordan,Lee,M,,,vball
```

Running `uv run onboard clean examples/roster.csv --out out/` prints:

```
Athletes processed:             15
Changes made:                   45
Athletes with missing fields:    2
Duplicates removed:              2
Flagged for review:              1
Fill in missing fields and check flagged rows before uploading ams_import.csv.
Wrote 4 files to out
```

From `changes.csv`:

```
row,athlete,field,before,after,reason
2,Tyler Brooks,sport,basball,Baseball,matched sport name
4,Marcus Rivera,dob,03-04-06,2006-03-04,standardized date (read as month/day/year)
5,Jordan Lee,sport,vball,Men's Volleyball,matched sport name (team chosen from athlete's sex)
7,Sofia Nguyen,email,sofia.nguyen@example,,"invalid email, left blank"
8,Tyler Brooks,row,Tyler Brooks,,duplicate of row 2
16,Liam Walsh,sport,Ultimate Frisbee,Ultimate Frisbee,unrecognized sport
```

From `email_draft.txt`:

```
I still need a few things from you:
- Jordan Lee: missing date of birth, email
- Sofia Nguyen: missing sex, email ("sofia.nguyen@example" doesn't look right)

Can you double-check these for me?
- Liam Walsh: which team is "Ultimate Frisbee"?

Just reply here whenever you get a chance and I'll fill in the rest.
```

## Future work

The next step is to create accounts directly through the Teamworks AMS, VALD and Catapult APIs. Each platform would sit behind a shared adapter interface, with fake API backends for testing so the tool can run without real credentials.
