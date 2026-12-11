# Put the project on GitHub (with a live dashboard link)

## 1. Create the repository
1. Sign in at github.com (create a free account if needed; use a professional username).
2. Click **+ → New repository**.
   - Name: `ecommerce-sales-analytics`
   - Description: `End-to-end e-commerce sales analytics: Python cleaning, MySQL analysis, Excel & Power BI dashboards`
   - **Public**
   - Do **not** tick "Add a README" (the project already has one).
3. Click **Create repository**. Keep the page open: it shows your repository URL.

## 2. Personalise the links first
In VS Code press **Ctrl+Shift+H** (Replace in Files), search for `YOUR-GITHUB-USERNAME` and replace it with your
GitHub username. It appears in `README.md` (3 places) and `dashboard/index.html` (1 place).

## 3. Push the code (PowerShell, in the project folder)
```powershell
git config --global user.name "Aakriti Pokhariya"
git config --global user.email "your-email@example.com"

git init
git add .
git commit -m "E-commerce customer and sales analytics project"
git branch -M main
git remote add origin https://github.com/YOUR-GITHUB-USERNAME/ecommerce-sales-analytics.git
git push -u origin main
```
The first push opens a browser window to sign in to GitHub. That's normal.

Check with `git status` that `data/raw/` and `.venv/` were **not** uploaded (`.gitignore` skips them).

## 4. Turn on the live dashboard (GitHub Pages)
1. In your repository: **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **GitHub Actions**.
3. Go to the **Actions** tab → **dashboard** workflow → **Run workflow** (or just push any change to `dashboard/`).
4. After about a minute your dashboard is live at:
   **`https://YOUR-GITHUB-USERNAME.github.io/ecommerce-sales-analytics/`**

Anyone can open it, no sign-in needed. That's the link for your resume and LinkedIn.

## 5. The green tick
The **tests** workflow (`.github/workflows/tests.yml`) runs the pipeline and `pytest` on every push. A green ✓ next to your commits shows reviewers the project runs. If it's red, open the Actions tab to see which step failed.

## 6. After you build the Power BI report
```powershell
git add powerbi/sales_dashboard.pbix images/powerbi_*.png
git commit -m "Add Power BI dashboard"
git push
```
Then add the screenshots to the README (there's a placeholder line for them).

## 7. Make it visible
- On your GitHub profile: **Customize your pins** → pin this repository.
- Resume project line:
  `E-Commerce Customer & Sales Analytics | SQL, Python (Pandas), Power BI, Excel | Live dashboard · GitHub`
  with the two words linked to your Pages URL and repository URL.
- LinkedIn: *Add section → Projects*, paste both links and one screenshot.
