---
title: athlete-onboard
---

`onboard` is a command-line tool that turns a messy roster from a coach into a clean, upload-ready import file for Teamworks AMS.

<p class="built-for">Built for Teamworks AMS <img src="assets/teamworks-logo.png" alt="Teamworks logo"></p>

[View the code on GitHub](https://github.com/quincy928/DSC190_Final)

## The problem

At UCSD Athletics, every new athlete needs accounts on several platforms. The information for those accounts comes from rosters that coaches put together, and no two look alike:

- Teams are abbreviated or misspelled ("MBB", "bball w", "basball")
- Sex is written as M, m, male or Male
- Dates come in several formats
- Emails are missing or invalid
- Some athletes are listed twice

Someone has to fix all of that by hand before creating accounts, then write back to the coach about what is missing. `onboard` does the cleanup in one command, assigns each athlete's AMS group and roles, keeps a record of every change and drafts the email.

## Install

You need [uv](https://docs.astral.sh/uv/). Inside a uv project, run:

```
uv add "git+https://github.com/quincy928/DSC190_Final.git"
```

## Use

```
uv run onboard clean roster.csv --out out/
```

Add `--sender "Pat"` to change the name that signs the coach email. The default is Carter.

### Roster columns

| Column | Required | Notes |
| --- | --- | --- |
| First name | Yes | |
| Last name | Yes | |
| Email Address | Yes | "Email" works too |
| Sex | Yes | "Gender" works too |
| Group | Yes | "Sport" or "Team" works too |
| Date of Birth | No | "DOB" works too |
| Phone number | No | "Phone" or "Cell" works too |

Roles always come from the AMS group, so any Role columns in the roster are ignored.

### Output files

| File in `out/` | What it contains |
| --- | --- |
| `cleaned.csv` | Rows that are ready to upload, with AMS groups and roles |
| `needs_review.csv` | Original rows that have errors, and what the errors are |
| `issues.csv` | Every error, warning and fix (only written if there are any) |
| `coach_message.txt` | An email to send the coach |

## How it decides

Every check has one of three results:

- **Error:** the row can't be uploaded, so it goes to `needs_review.csv`. Examples are a blank email or a group that could mean two things.
- **Warning:** the row is uploaded, but someone should confirm a detail. Examples are a missing date of birth or a best guess at a misspelled team.
- **Fix:** the tool corrected the value itself, such as "f" to "Female".

It never guesses an athlete's sex from their name, and it never guesses a Track & Field event group. The [validation rules](VALIDATION_RULES.md) list every check.

## Example

The repo includes a [sample roster](https://github.com/quincy928/DSC190_Final/blob/main/examples/roster.csv) of made-up athletes.

### The roster

It starts like this:

```
First Name,Last Name,Email Adress,DOB,Sex,Phone,Group,Role,Role2
Tyler,Brooks,tbrooks@example.edu,3/4/2006,M,858-555-0101,MBB,,
  Maya ,Chen,MChen@Example.edu ,2006-03-14,f,(858) 555-0102,wsoc,athlete,soccer??
HANNAH,O'BRIEN,hobrien@example.edu,11/22/2005,FEMALE,1 858 555 0103,bball w,,
Andre,Mitchell,amitchell@example.edu,"March 4, 2007",Male,8585550104,Men’s Basketball_Current,Player,
```

### Terminal output

Running `uv run onboard clean examples/roster.csv --out out/` prints:

```
Rows in:              29
Duplicates removed:    2
Uploadable:           12
Errors:               16
Warnings:              9
Fixes:                79
Files written to out
```

### Issues found

From `issues.csv`:

```
row,athlete,field,level,message,suggested_fix
3,Maya Chen,Role,FIX,"Ignored ""athlete, soccer??""; roles come from the group",
4,Hannah O'Brien,Group,FIX,"Changed ""bball w"" to ""Women's Basketball_Current""",
9,Marcus Rivera,Group,ERROR,"""track"" did not resolve to a group: No event group. Need sprints/jumps, throws, or distance.","Ask the coach. No event group. Need sprints/jumps, throws, or distance."
12,Ethan McDonald,Group,WARNING,"""basball"" is not a known name, best guess is Baseball_Current (93% match)",Ask the coach to confirm Baseball
15,Diego Morales,Date of Birth,FIX,"Changed ""5/17/2006"" to ""2006-05-17""",
15,Diego Morales,Group,FIX,"Changed ""WSOC"" to ""Women's Soccer_Current""",
15,Diego Morales,Sex,ERROR,Sex is Male but the group is Women's Soccer_Current,Confirm with the coach which is correct
23,Ben Foster,Email Address,ERROR,Email is blank,Ask the coach for the athlete's email
25,Tyler Brooks,Row,FIX,Dropped exact duplicate of row 2,
```

### Email to the coach

From `coach_message.txt`:

```
Hi Coach,

Thanks for sending the roster over! I went through 27 athletes and 12 are ready to upload.

I tidied up 19 dates of birth, 22 sex entries, 6 phone numbers, 18 team names, 7 names and 2 emails along the way. I also dropped 2 duplicate rows.

I can't add these athletes until I hear back from you:
- Jordan Lee: I need their sex (Male or Female).
- Marcus Rivera: Which team or event group is "track"? No event group. Need sprints/jumps, throws, or distance.
- Diego Morales: Sex says Male but the team says "WSOC", which one is right?
- Ben Foster: I need their email.

These are good to go, but can you help me with a few details?
- Ethan McDonald: Is "555-0112" the right phone number? I read "basball" as Baseball, is that right?
- Lucas Wright: Is their email lwright@gmial.com, or did you mean lwright@gmail.com? Is "ask his mom" the right phone number?
```

## Future work

The next step is an `AmsExporter` that uses the `teamworksams` package to create accounts directly in AMS, generating usernames and passwords as it goes. After that, the same approach could extend to VALD and Catapult.
