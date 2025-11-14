# Quick Git Setup & Upload Guide

## 🚀 Fast Track to GitHub

Follow these commands in order to upload your project to GitHub.

### Step 1: Initialize Git Repository
```powershell
# You're already in D:\Hyper_one
git init
```

### Step 2: Review What Will Be Committed
```powershell
# Check which files will be tracked
git status

# Expected: Source code, documentation, configuration
# NOT expected: data/*.xlsx, outputs/reports/*.csv, __pycache__/
```

### Step 3: Add All Files
```powershell
git add .
```

### Step 4: Verify .gitignore is Working
```powershell
# This should NOT show your Excel data file or generated outputs
git status

# If you see unwanted files, they should appear as "untracked"
# The .gitignore file is protecting them
```

### Step 5: Create First Commit
```powershell
git commit -m "Initial commit: HyperOne Retail Intelligence Dashboard"
```

### Step 6: Create GitHub Repository

1. Open https://github.com in your browser
2. Sign in to your GitHub account
3. Click the "+" icon in the top right
4. Select "New repository"
5. Fill in:
   - **Repository name:** `Hyper_one` (or your preferred name)
   - **Description:** `Retail Intelligence & Profitability Dashboard with Streamlit`
   - **Visibility:** Public or Private (your choice)
   - **DO NOT CHECK:** "Initialize this repository with a README"
   - **DO NOT ADD:** .gitignore or license (we already have them)
6. Click "Create repository"

### Step 7: Connect to GitHub

GitHub will show you some commands. Use these:

```powershell
# Add your GitHub repository as remote
# Replace YOUR_USERNAME and YOUR_REPO_NAME with your actual values
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Rename branch to main (GitHub's default)
git branch -M main

# Push your code to GitHub
git push -u origin main
```

**Example:**
If your username is `john_doe` and repository is `Hyper_one`:
```powershell
git remote add origin https://github.com/john_doe/Hyper_one.git
git branch -M main
git push -u origin main
```

### Step 8: Enter Credentials

When prompted:
- **Username:** Your GitHub username
- **Password:** Use a **Personal Access Token** (not your GitHub password)

**To create a Personal Access Token:**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token" → "Generate new token (classic)"
3. Give it a name: "Hyper_one Upload"
4. Select scope: Check "repo" (full control of private repositories)
5. Click "Generate token"
6. **COPY THE TOKEN** (you won't see it again)
7. Use this token as your password when pushing

### Step 9: Verify Upload

1. Refresh your GitHub repository page
2. You should see all your files
3. README.md should display automatically
4. Check that:
   - ✅ Source code is there (`src/` folder)
   - ✅ Documentation is there (`.md` files)
   - ✅ `.gitignore` is there
   - ✅ LICENSE is there
   - ❌ Data files are NOT there (protected by .gitignore)
   - ❌ `__pycache__` is NOT there (protected by .gitignore)

### Step 10: Polish Your Repository

#### Add Topics/Tags
1. On your repository page, click "⚙️" next to "About"
2. Add topics: `python`, `streamlit`, `analytics`, `retail`, `dashboard`, `forecasting`, `data-science`
3. Add website (if you deploy it)
4. Save changes

#### Update README with Correct Links
```powershell
# Replace YOUR_USERNAME in README.md with your actual username
# You can edit on GitHub directly or locally and push again
```

## 🆘 Troubleshooting

### Problem: "Permission denied (publickey)"
**Solution:** You're trying to use SSH without setting it up. Use HTTPS instead:
```powershell
git remote set-url origin https://github.com/YOUR_USERNAME/Hyper_one.git
```

### Problem: "Support for password authentication was removed"
**Solution:** Use a Personal Access Token instead of password (see Step 8).

### Problem: Files you don't want are being tracked
**Solution:** 
```powershell
# Remove file from Git but keep it locally
git rm --cached path/to/unwanted/file

# Commit the removal
git commit -m "Remove unwanted file"

# Push the change
git push
```

### Problem: Excel data file is being uploaded
**Solution:** The .gitignore should prevent this. Check:
```powershell
# See if file is tracked
git status

# If it shows as tracked, remove it
git rm --cached "data/أجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx"
git commit -m "Remove data file from repository"
git push
```

### Problem: Git asks for credentials every time
**Solution:** Cache your credentials:
```powershell
# Cache for 1 hour (3600 seconds)
git config --global credential.helper cache

# Or cache for 8 hours (28800 seconds)
git config --global credential.helper 'cache --timeout=28800'
```

## 📋 Quick Command Reference

```powershell
# Check status
git status

# Add files
git add .

# Commit changes
git commit -m "Your message"

# Push to GitHub
git push

# Pull from GitHub
git pull

# View remote URL
git remote -v

# Change remote URL
git remote set-url origin NEW_URL
```

## ✅ Success Checklist

After completing all steps:
- [ ] Git repository initialized
- [ ] Files committed locally
- [ ] GitHub repository created
- [ ] Code pushed to GitHub
- [ ] Repository visible on github.com
- [ ] README displays correctly
- [ ] No sensitive data visible
- [ ] Topics/tags added
- [ ] License visible

## 🎉 You're Done!

Your project is now on GitHub and ready to share!

**Next steps:**
- Share the repository URL with your team
- Set up collaborators if needed
- Enable GitHub Issues for bug tracking
- Consider deploying to Streamlit Cloud
- Keep the repository updated with new features

---

**Need the full setup details?** See `GITHUB_UPLOAD_CHECKLIST.md`  
**Need deployment help?** See `DEPLOYMENT.md`  
**Need contribution guidelines?** See `CONTRIBUTING.md`

