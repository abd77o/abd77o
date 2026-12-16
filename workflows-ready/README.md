# Enable Daily Auto-Update (10 seconds)

Because the initial push didn't use the `workflow` OAuth scope, GitHub requires adding the Actions workflow file manually once:

1. Open your repo **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**.
2. Click **Add file → Create new file** in `abd77o/abd77o`.
3. Name it: `.github/workflows/update-profile.yml`
4. Paste the exact contents of [`update-profile.yml`](./update-profile.yml) and commit.
5. Open the **Actions** tab → **Update Profile Stats & SVGs** → **Run workflow**.

From then on, `stats-panel.svg`, `contributions.svg`, `project-devanvil.svg`, and `project-7disc.svg` update automatically every day at `04:00 UTC` (06:00 Cairo) using only public repositories.
