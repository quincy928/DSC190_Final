# Roster validation rules

Every check produces one of three levels:

- **ERROR**: the row cannot be uploaded. It goes to the review list and is left out of `cleaned.csv`.
- **WARNING**: the row is uploaded, but the issue is listed in the email to the coach.
- **FIX**: the tool corrected the value itself. Logged in `issues.csv` only.

Every ERROR and WARNING carries a suggested fix.

## Columns

| Column | Status | Source |
|---|---|---|
| First name | Required | roster |
| Last name | Required | roster |
| Email Address | Required | roster |
| Sex | Required | roster |
| Group | Required | roster, resolved through `ams_group_aliases.json` |
| Role, Role2 | Required | derived from Group via `ams_group_roles.json`, never taken from the roster |
| Role3 | Required only when the group has 3+ roles (Throws, Cross Country) | derived from Group |
| Role4 | Required only when the group has 4 roles (Cross Country) | derived from Group |
| Date of Birth | Nice to have | roster |
| Phone number | Nice to have | roster |

Groups carry 2 to 4 roles, so output has Role, Role2, Role3 and Role4. Columns beyond the group's role count are left blank.

## Names

| Check | Level | Suggested fix |
|---|---|---|
| First or last name blank | ERROR | Ask the coach for the athlete's full name |
| Extra whitespace, ALL CAPS or all lowercase | FIX | Trim and title-case, keeping particles like "de", "Mc", "O'" intact |
| Name contains digits or symbols other than `' - .` | WARNING | Confirm spelling with the coach |

## Email

| Check | Level | Suggested fix |
|---|---|---|
| Blank | ERROR | Ask the coach for the athlete's email |
| Invalid format | ERROR | Ask the coach to confirm the address |
| Likely domain typo (gmial.com, ucsd.edi) | WARNING | Suggest the corrected domain; do not auto-apply |
| Same email on two rows | ERROR on the later row | Confirm whether it's a duplicate athlete or a typo |
| Uppercase or whitespace | FIX | Lowercase and trim |

## Sex

| Check | Level | Suggested fix |
|---|---|---|
| M, m, male, MALE, men | FIX | Normalize to `Male` |
| F, f, W, female, women | FIX | Normalize to `Female` |
| Blank, and the Group needs gender to resolve | ERROR | Ask the coach for the athlete's sex |
| Blank, and the Group already resolved | ERROR | Ask the coach (Sex is required for upload) |
| Unrecognized value | ERROR | Ask the coach |
| Contradicts a gendered group (Sex=Male, Group=WSOC) | ERROR | Confirm which is correct |

Never infer sex from a first name.

## Group and roles

Resolution follows `lookup_order` in `ams_group_aliases.json`.

| Check | Level | Suggested fix |
|---|---|---|
| Exact alias match | FIX | Replace with the leaf group |
| Resolved through gender token or Sex column | FIX | Replace with the leaf group |
| Ambiguous alias (track, multis, bb) | ERROR | Use the reason from the alias table, e.g. "need sprints/jumps, throws, or distance" |
| Fuzzy match at or above the cutoff | WARNING | Show the guess and confidence and ask the coach to confirm |
| Fuzzy match below the cutoff, or no match | ERROR | Ask the coach for the athlete's sport |
| Fuzzy match to a Track & Field leaf | ERROR | Never auto-accept; ask for the event group |
| Resolves to an excluded group (Concussion_Current, Post-Op_Current) | ERROR | Medical-status groups are assigned by hand |
| Resolves to a non-assignable parent | ERROR | Pick the Men's/Women's leaf group |
| Roster has its own Role values | FIX | Ignore them; roles always come from the group |
| Group is Men's Cross Country_Current | WARNING | The "Men's Cross Country" role has no data permissions yet |

Output invariants, checked on every row of `cleaned.csv`:

- Group is a key in `groups`, not in `excluded_groups` or `non_assignable_parents`.
- The role columns, in order, exactly equal that group's role list.
- "All ICA Athletes" is always the first role, with that exact casing.
- Role columns past the group's role count are blank.
- An athlete never carries both "Men's Cross Country" and "Women's Cross Country", and the one they carry matches their Sex.

## Date of Birth

| Check | Level | Suggested fix |
|---|---|---|
| Blank | WARNING | Ask the coach for the DOB |
| Parseable in any common format | FIX | Normalize to YYYY-MM-DD |
| Unparseable | WARNING | Leave blank and ask the coach |
| Implies age under 16 or over 30 | WARNING | Confirm with the coach (likely a typo) |
| Ambiguous day/month (03/04/2006) | FIX | Parse as US month-first and log it |

## Phone number

| Check | Level | Suggested fix |
|---|---|---|
| Blank | (none) | Optional; no message |
| 10 digits after stripping punctuation, or 11 starting with 1 | FIX | Normalize to `(XXX) XXX-XXXX` |
| Anything else | WARNING | Leave as-is and ask the coach to confirm |

## Duplicates

| Check | Level | Suggested fix |
|---|---|---|
| Exact duplicate row (after normalization) | FIX | Drop the later row |
| Same first + last + group, different email | WARNING | Ask the coach which email is correct |
