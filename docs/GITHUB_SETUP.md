# Connect this project to GitHub

This project is separate from the surrounding course PDFs. A local repository
uses `main`; no remote, account credentials, GitHub repository or public upload
is configured by this setup.

1. In your GitHub account or team organization, create an empty repository, e.g.
   `cs5342-group14-identity-labeler`. Choose visibility according to the team's
   course rules. Do not initialize another README or .gitignore there.
2. In this project directory, inspect and commit the files:

```bash
git status --short
git add .
git commit -m "Add baseline identity-risk labeler and detector interface"
```

3. Replace `YOUR_OWNER` and `YOUR_REPO` with the actual repository, then connect:

```bash
git remote add origin https://github.com/YOUR_OWNER/YOUR_REPO.git
git push -u origin main
```

Use GitHub's normal sign-in/key flow. Do not put passwords, tokens or app
passwords into code, shell command URLs, or tracked configuration files.
Git ignores `.env`, outputs, private collection data and live configuration.

4. Invite teammates through GitHub settings. Each teammate should use a feature
   branch and a pull request. The provided workflow runs the unit suite on pushes
   and pull requests with Python 3.10 and 3.13; hosted CI is only verified after
   it actually runs in GitHub.

The [course repository](https://github.com/cornelltech/cs5342-spring2025/tree/main/bluesky-assign3)
provides starter code for optional practice. The Fall 2026 PDF specifies
Gradescope for final deliverables and does not require a new GitHub repository.
