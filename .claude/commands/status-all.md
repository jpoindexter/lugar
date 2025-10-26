Display status overview of all worktrees at once.

This provides a quick "dashboard" view of the entire parallel development state.

Steps:

1. **Get list of all worktrees**:

   ```bash
   git worktree list
   ```

2. **For each worktree** (main, database, scrapers, ai-agents, telegram-bot):
   Collect the following information:

   a. **Current branch**:

      ```bash
      git -C <worktree-path> branch --show-current
      ```

   b. **Uncommitted changes count**:

      ```bash
      git -C <worktree-path> status --porcelain | wc -l
      ```

   c. **Commits ahead/behind main**:

      ```bash
      git -C <worktree-path> rev-list --left-right --count main...HEAD
      ```

   d. **Last commit message**:

      ```bash
      git -C <worktree-path> log -1 --oneline
      ```

   e. **Test status** (if tests exist):

      ```bash
      # Run quick test check (non-blocking)
      pytest --collect-only -q 2>/dev/null && echo "✓" || echo "?"
      ```

3. **Format as table**:

   ```
   ╔═══════════════════════════════════════════════════════════════════════════════╗
   ║                      LUGAR WORKTREE STATUS DASHBOARD                           ║
   ╠══════════════╦══════════════╦═════════╦══════════╦══════════════════════════════╣
   ║ Worktree     ║ Branch       ║ Changes ║ Ahead/Behind ║ Last Commit             ║
   ╠══════════════╬══════════════╬═════════╬══════════╬══════════════════════════════╣
   ║ main         ║ main         ║ 0       ║ -        ║ docs: add commands       ║
   ║ database     ║ feature/db   ║ 3       ║ +5 / -0  ║ feat(db): add models     ║
   ║ scrapers     ║ feature/scr  ║ 0       ║ +12 / -2 ║ feat(scraper): idealista ║
   ║ ai-agents    ║ feature/ai   ║ 1       ║ +8 / -1  ║ feat(ai): filter agent   ║
   ║ telegram-bot ║ feature/tg   ║ 7       ║ +15 / -3 ║ WIP: bot commands        ║
   ╚══════════════╩══════════════╩═════════╩══════════╩══════════════════════════════╝

   Legend:
   - Changes: Uncommitted changes count
   - Ahead/Behind: +N commits ahead of main / -N commits behind main
   ```

4. **Highlight worktrees needing attention**:

   ```
   ⚠️  Attention needed:

   • telegram-bot - 7 uncommitted changes
     → Run: cd .trees/telegram-bot && /test-worktree
     → Then: /ship telegram-bot

   • scrapers - 2 commits behind main
     → Run: /sync-worktree scrapers

   • database - Ready to ship! (no uncommitted changes, tests passing)
     → Run: /ship database
   ```

5. **Show helpful next actions**:

   ```
   Quick Actions:
   - Sync all worktrees:
     /sync-worktree database && /sync-worktree scrapers && /sync-worktree ai-agents && /sync-worktree telegram-bot

   - Ship features ready for review:
     /ship database
     /ship scrapers

   - View specific worktree:
     cd .trees/scrapers && git status
   ```

**Examples:**

- `/status-all` → Show status of all worktrees

**When to use:**

- Start of day - see what's in progress
- Before creating PRs - see which features are ready
- After pulling main - see which worktrees are behind
- When context switching between features

**Time saved:** ~5-7 minutes (vs manually checking each worktree)

**Output customization:**

- Color-coded: Green for clean, Yellow for uncommitted changes, Red for behind main
- Emoji indicators: ✓ (clean), ⚠️ (needs attention), 🔴 (conflicts)
