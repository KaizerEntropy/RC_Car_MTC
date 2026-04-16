# GitHub Upload Instructions

Complete guide to upload this project to GitHub.

## Step 1: Create GitHub Account (if needed)

Go to [github.com](https://github.com) and sign up.

## Step 2: Create a New Repository on GitHub

1. Go to https://github.com/new
2. Fill in:
   - **Repository name**: `MTC_Club_Recruitment_Project`
   - **Description**: `Modular autonomous RC-car software for Raspberry Pi & Arduino`
   - **Public/Private**: Choose your preference
3. **Do NOT** check "Initialize this repository with a README" (we have one)
4. Click **Create repository**
5. Copy the HTTPS URL shown (e.g., `https://github.com/yourusername/MTC_Club_Recruitment_Project.git`)

## Step 3: Configure Git (First Time Only)

Set up git with your GitHub credentials:

```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Verify
git config --global --list
```

## Step 4: Initialize Repository & Push

From the project directory:

```bash
cd /home/diptarko-bhattacharjee/Desktop/Diptarko/Codes/Projects/Python/MTC_Club_Recruitment_Project

# Initialize git (if not already a git repo)
git init

# Add all files (respects .gitignore)
git add .

# Create initial commit
git commit -m "Initial commit: modular autonomous RC-car software"

# Add GitHub as remote (replace with YOUR URL)
git remote add origin https://github.com/yourusername/MTC_Club_Recruitment_Project.git

# Rename default branch to 'main'
git branch -M main

# Push to GitHub
git push -u origin main
```

## Step 5: Verify Upload

Check that files are on GitHub:

```bash
# View remote
git remote -v

# Check status
git status
# Should show: "On branch main, Your branch is up to date with 'origin/main'"

# View last commits
git log --oneline
```

Then visit:
```
https://github.com/yourusername/MTC_Club_Recruitment_Project
```

## That's It! ✅

Your project is now on GitHub. All 10 ready files are included:

✅ `.gitignore` - Excludes unnecessary files  
✅ `LICENSE` - MIT license  
✅ `CONTRIBUTING.md` - How to contribute  
✅ `INSTALLATION.md` - Setup instructions  
✅ `QUICKSTART.md` - 5-minute quick start  
✅ `.github/workflows/tests.yml` - Automated testing (CI/CD)  
✅ `.github/ISSUE_TEMPLATE/bug_report.md` - Bug report template  
✅ `.github/ISSUE_TEMPLATE/feature_request.md` - Feature request template  
✅ `.github/pull_request_template.md` - PR template  
✅ `README.md` - Already exists, provides overview  

## Optional: GitHub CLI Method

If you have [GitHub CLI](https://cli.github.com/) installed:

```bash
# Authenticate
gh auth login

# Create and push in one command
gh repo create MTC_Club_Recruitment_Project --source=. --remote=origin --push --public
```

## Optional: Using SSH (More Secure)

If you prefer SSH authentication:

```bash
# Generate SSH key (if you don't have one)
ssh-keygen -t ed25519 -C "your.email@example.com"

# Add to SSH agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# Add key to GitHub: https://github.com/settings/keys

# Clone using SSH URL instead of HTTPS:
git remote set-url origin git@github.com:yourusername/MTC_Club_Recruitment_Project.git
```

## Ongoing Workflow

After initial upload, use this daily workflow:

```bash
# Make changes to files...

# Check what changed
git status

# Add changed files
git add .

# Commit with clear message
git commit -m "Fix: improve lane detection"

# Push to GitHub
git push origin main
```

## Common Git Commands Reference

```bash
# Clone someone else's repo
git clone https://github.com/username/repo.git

# View commit history
git log --oneline
git log -p  # with changes

# View differences
git diff               # unstaged changes
git diff --cached      # staged changes

# Create a local branch
git checkout -b feature/my-feature

# Switch branches
git checkout main

# Merge branches
git merge feature/my-feature

# Delete branch
git branch -d feature/my-feature

# Pull latest changes
git pull origin main

# Undo last commit (keep changes)
git reset --soft HEAD~1

# Discard local changes
git checkout -- filename
```

## Troubleshooting

### "Permission denied (publickey)"
- Check SSH key setup
- Or use HTTPS URL instead with: `git remote set-url origin https://github.com/...`

### "fatal: destination path 'repo' already exists"
- The directory is already a git repo
- Use `git add . && git commit -m "..."` instead of `git init`

### "Updates were rejected because the remote contains work that you do not have locally"
- Pull first: `git pull origin main`
- Then push: `git push origin main`

### Want to reset and start over?
```bash
# Remove git history
rm -rf .git

# Start fresh
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/.../repo.git
git push -u origin main
```

## Support

- GitHub Help: https://help.github.com
- Git Documentation: https://git-scm.com/doc
- GitHub Community Forums: https://github.community
