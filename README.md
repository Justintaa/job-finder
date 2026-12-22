# Job Finder

A Python tool that checks company job pages every day, filters out the jobs I'm not qualified for, and sends the new matches to my phone.

Job sites kept showing me "entry-level" roles that wanted 3 to 5 years of experience. Job Finder reads the whole posting, not just the title, and tells me why each job fits or doesn't.

It currently watches 71 companies. A typical run reads more than 9,000 postings and narrows them down to about 15 worth a look.

## Example

```
3. Junior Software Engineer | tastytrade | Chicago, IL
   Match:   GOOD (67%)  << BEGINNERS WELCOME  << NEAR YOU
   Years:   1+
   Have:    Java, JavaScript
   Missing: Ruby
   Pay:     $90,000 - $115,000
   Link:    https://job-boards.greenhouse.io/tastytrade/jobs/6303681004
```

It also explains what it skipped:

```
- Software Engineer, Early Career | imc: wants 3+ years
```

## How it works

1. **Collect:** downloads postings from the public Greenhouse, Lever, and Ashby job APIs and puts them all in one format.
2. **Filter:** drops jobs with the wrong title or location, too many required years, a security clearance, or a current-students-only rule.
3. **Score:** compares the skills in the posting to my profile. Required skills count twice as much as nice-to-haves.
4. **Find pay:** looks for salary numbers on lines that talk about pay.
5. **Remember:** saves the jobs it has already shown, so each run only shows new ones.
6. **Alert:** sends the best new matches to my phone with [ntfy](https://ntfy.sh).

GitHub Actions runs it three times a day, so my computer doesn't have to be on. GitHub can start scheduled runs hours late, so one run a day wasn't reliable enough.

## Run it yourself

You need Python 3.10 or newer. There are no packages to install.

```
git clone https://github.com/Justintaa/job-finder.git
cd job-finder
python job_finder.py
```

| Command | What it does |
|---|---|
| `python job_finder.py` | Shows only new jobs |
| `python job_finder.py --all` | Shows every match, plus what was skipped and why |
| `python job_finder.py --test` | Sends a test alert to your phone |
| `python find_companies.py` | Tests a list of company names and adds the ones with jobs for you |

**Make it yours:** edit `profile.json` with your skills, job titles, cities, and the most years of experience you want to see. Edit `companies.json` to change which companies it checks.

**Phone alerts (optional):** install the ntfy app, subscribe to a channel name that's hard to guess, and create a `settings.json` file:

```json
{ "ntfy_channel": "your-channel-name" }
```

**Daily runs (optional):** in your own copy of the repo, add your channel name as an Actions secret called `NTFY_CHANNEL`. The schedule is in `.github/workflows/daily.yml`.

## Fixing wrong matches

Real postings are messy, so I check results against the original listings and fix what's wrong. For example:

- **"$10,000" shown as a salary:** it was a yearly health benefit. The tool now ignores small amounts and only reads lines that mention pay.
- **Missing salaries:** one company writes `130,000 - 180,000 USD` with no dollar sign, so the `$` is now optional.
- **"Spring 2027" counted as the Spring framework:** it now has to say something like "Spring Boot."

## Limits

- It only sees companies that use Greenhouse, Lever, or Ashby. Many large employers use other systems.
- The match score is a rough guess based on a fixed list of skills.
- If a posting lists different pay by state, it shows the first range.

## Built with AI help

I built this with Claude as an AI coding assistant. I wrote the salary detection myself, with guidance, and tested the results against live postings.
