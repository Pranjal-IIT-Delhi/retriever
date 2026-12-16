# how-git-undo

**Question:** How do I undo my last git commit but keep the changes?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1499 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 16.2.

## Queries

1. How do I undo my last git commit but keep the changes?
2. undo last git commit keep changes

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | undo last git commit keep changes | results | 6 | 0.89 |  |
| wikipedia | undo last git commit keep changes | results | 6 | 0.984 |  |
| exa | How do I undo my last git commit but keep the changes? | results | 6 | 1.063 |  |
| tavily | How do I undo my last git commit but keep the changes? | results | 6 | 1.297 |  |
| wikipedia | How do I undo my last git commit but keep the changes? | results | 6 | 1.531 |  |
| tavily | undo last git commit keep changes | results | 6 | 1.859 |  |
| jina | How do I undo my last git commit but keep the changes? | results | 6 | 2.297 |  |
| jina | undo last git commit keep changes | results | 6 | 3.39 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | dev.to | Git Undo Last Commit: Keep Changes, Stay Safe - DEV Community |  | https://dev.to/mrsaynothing/git-undo-last-commit-keep-changes-stay-safe-449c |
| 2 | read | coddy.tech | Git Undo Last Commit - Keep or Discard Changes \| Coddy |  | https://coddy.tech/git-commands/git-undo-last-commit |
| 3 | read | devopsness.com | How to Undo the Last Git Commit (Every Case) \| DevOpsNess |  | https://www.devopsness.com/blog/git-undo-last-commit |
| 4 | not needed | stackoverflow.com | Can I delete (or undo) a git commit but keep the changes? | trying the Internet Archive copy | https://stackoverflow.com/questions/15772134/can-i-delete-or-undo-a-git-commit-but-keep-the-changes |
| 5 | read | oneonic.com | How to Undo Recent Commits in Git: Complete Guide for Developers |  | https://oneonic.com/how-to-undo-the-most-recent-commits-in-git-a-complete-guide |
| 6 | blocked | stackoverflow.com | How to un-commit last un-pushed git commit without losing the changes | HTTP 403 | https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes |
| 7 | read | en.wikipedia.org | Version control |  | https://en.wikipedia.org/wiki/Version_control |
| 8 | read | git-scm.com | Git - git-reset Documentation |  | https://git-scm.com/docs/git-reset |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Git Undo Last Commit - Keep or Discard Changes \| Coddy (145 words)

https://coddy.tech/git-commands/git-undo-last-commit  

````text
Git undo last commit FAQ
How do I undo the last commit but keep the changes?
git reset --soft HEAD~1. This removes the last commit but leaves its changes staged, so you can re-commit them right away. For the changes to sit unstaged in your working tree instead, use git reset HEAD~1 (the default mode).
How do I undo the last commit and delete the changes?
git reset --hard HEAD~1. This removes the commit and discards its changes from your working tree. It's destructive - if you might need the work, use --soft instead, or recover later via git reflog.
What if I only need to fix the commit message?
git commit --amend. It reopens the last commit so you can edit its message (and re-stage files if needed) without creating a separate commit. Avoid amending a commit you've already pushed, since it rewrites history.
````

### P2: How to Undo the Last Git Commit (Every Case) (139 words)

https://www.devopsness.com/blog/git-undo-last-commit  

````text
Questions people ask
How do I undo the last commit but keep my changes?
Run git reset --soft HEAD~1 to keep the changes staged, or git reset HEAD~1 to keep them as unstaged modifications. Both remove only the commit; your files are untouched. Use the soft form when you just want to re-commit with a different message or grouping, and the mixed form when you want to split the work into several smaller commits.
How do I undo a commit that is already pushed?
On a shared branch, run git revert HEAD and push the result. It adds a new commit that reverses the bad one, so nobody else's history breaks. Only on a branch nobody else uses should you git reset and then git push --force-with-lease, which refuses to overwrite the remote if someone pushed in the meantime.
````

### P3: Git Undo Last Commit - Keep or Discard Changes \| Coddy (102 words)

https://coddy.tech/git-commands/git-undo-last-commit  

````text
Git: Undo the Last Commit
Last updated
To undo the most recent commit, decide what should happen to its changes. Keep them staged with git reset --soft HEAD~1, keep them unstaged with a plain git reset HEAD~1, or throw them away with git reset --hard HEAD~1. If the commit is only slightly wrong, git commit --amend fixes it in place. If it's already pushed, use git revert instead of rewriting history. To undo an older commit or several at once, see the git undo commit page.
Try these in the terminal playground - a real shell in your browser, nothing to install.
````

### P4: How to Undo the Last Git Commit (Every Case) (149 words)

https://www.devopsness.com/blog/git-undo-last-commit  

````text
How to Undo the Last Git Commit (Every Case)
You committed too early, wrote a bad message, or included the wrong file. Here's the decision tree for undoing a Git commit safely, by what you actually want to keep.
Key takeaways
- To undo the last Git commit and keep the work staged, run git reset --soft HEAD~1; use git reset HEAD~1 to keep it unstaged, and git reset --hard HEAD~1 only to delete it.
- If the commit is already pushed to a shared branch, run git revert HEAD instead. git reflog recovers commits you reset away.
On this page
To undo the last commit and keep your changes, run git reset --soft HEAD~1 (changes stay staged) or git reset HEAD~1 (changes stay unstaged). To throw the work away, git reset --hard HEAD~1. If the commit is already pushed to a shared branch, use git revert HEAD instead.
````

### P5: Git Undo Last Commit: Keep Changes, Stay Safe (129 words)

https://dev.to/mrsaynothing/git-undo-last-commit-keep-changes-stay-safe-449c  

````text
Related on the site: Git Revert vs Reset: Which One Saves Your History?.
TL;DR: to undo the last commit but keep the changes, run git reset --soft HEAD~1 (changes stay staged) or git reset HEAD~1 (changes stay in your working tree). If the commit is already pushed, run git revert HEAD instead — it creates a new commit that undoes it without rewriting history. Those three commands cover almost every "I committed too early" moment. The rest of this guide walks through each case with copy-paste commands, explains the difference between --soft, --mixed and --hard, and shows how to recover if something goes wrong. Every command below works on any recent Git install on Linux, macOS or Windows.
How do I undo the last commit but keep the changes?
````

### P6: Git Undo Last Commit - Keep or Discard Changes \| Coddy (82 words)

https://coddy.tech/git-commands/git-undo-last-commit  

````text
How do I undo the last commit after pushing it?
git revert HEAD. Revert creates a new commit that reverses the last one, leaving history intact - the safe choice for shared branches. Resetting a pushed commit forces everyone else to reconcile a rewritten branch.
Can I practice this online?
Yes. Open the terminal playground to run these commands in a real shell in your browser - nothing to install. Coddy's free interactive Git course also covers undoing changes step by step.
````

### P7: Git Undo Last Commit: Keep Changes, Stay Safe (137 words)

https://dev.to/mrsaynothing/git-undo-last-commit-keep-changes-stay-safe-449c  

````text
git revert HEAD
git push
Everyone who pulls simply gets a new commit that removes the old one's changes. No force-push, no broken colleagues. If you need to undo a run of commits, revert a range: git revert --no-commit HEAD~3..HEAD && git commit.
The alternative — git reset --hard HEAD~1 && git push --force-with-lease — is only acceptable on a branch nobody else builds on, and --force-with-lease (never plain --force) is the only safe form because it refuses if someone pushed in the meantime. Force-pushing shared branches is how teams lose commits and CI logs mysteriously stop matching anyone's checkout.
How do I undo the last commit but keep it around for later?
Sometimes the commit is good work at the wrong address — on the wrong branch, or too early. Instead of undoing it, move it:
````

### P8: How to Undo the Last Git Commit (Every Case) (144 words)

https://www.devopsness.com/blog/git-undo-last-commit  

````text
git reset --soft HEAD~3    # undo last 3 commits, keep all their changes staged
git reset --hard HEAD~3    # undo last 3 commits and delete their changes
For pushed commits, revert a range instead:
git revert --no-commit HEAD~3..HEAD
git commit -m "revert the last three commits"
HEAD~3..HEAD covers the last three commits (the range excludes HEAD~3 itself). --no-commit stacks the reversals so you get one clean commit instead of three.
You reset too far and lost a commit
This is the part nobody tells you, and it's the reason reset is less scary than it looks. Git keeps a log of everywhere HEAD has been, even after a hard reset.
git reflog
You'll get a list like a1b2c3d HEAD@{1}: commit: the thing you thought you nuked. Find the hash of the commit you want back and either check it out or reset to it:
````

## Prompt as sent

### System

````text
You answer a question from source passages, for a reader who wants to understand quickly. Today's date is 2026-12-16. Write in the language the question is written in.

You get the question, passages (P1, P2, ...) and, after the first round, the answer so far and the facts it cites (C1, C2, ...). In one reply:

1. facts: the quotes you rely on. For each, copy the exact words of ONE passage that state the fact, 6 to 40 words, character for character, without adding or changing anything; set passage_id to that passage and give it a new id (F1, F2, ...). A fact whose quote is not in the passage it names is thrown out, and so is every item that cites only it. Keep the subject exact: never take a fact about one thing for another thing the passage mentions.
2. answer: the whole answer. Keep what is still right in the answer so far and extend or correct it with the new facts. Every item lists in `claims` the ids of the facts it relies on (new F ids or earlier C ids). Use only those facts: never add numbers, dates, names, causes or conclusions from memory. If the facts only partly answer the question, say so in caveats.
   - When a number must be worked out from the facts' numbers (a difference between years, a total, a unit conversion), do not work it out: put the calculation in `calc` ("2011 - 1969", "3.2 m to ft") and write {result} in the text where the number goes. Code works it out.
   - tldr: the direct answer first, at most 25 words. Then only the blocks that help, listed in `sections` in reading order: key_points (2-5; `term` in 1-4 words, `text` one or two short sentences), numbers, table (comparing 2+ things), steps, tradeoffs, example, caveats, details, glossary. Short sentences, everyday words, no filler. Leave unused blocks empty: [] for lists, null for table, tradeoffs and example.
3. assumption: if the question takes for granted something unusual that may not be true (that a thing exists, that an event happened), that as one plain sentence ("A human has walked on Mars."). Otherwise empty; most questions have none.
4. follow_ups: what the question asks that the facts do not answer yet, as up to 3 standalone questions to search for (names spelled out, no search operators). Empty when the answer is complete.
````

### User

````text
QUESTION:
How do I undo my last git commit but keep the changes?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Git Undo Last Commit - Keep or Discard Changes | Coddy)
Git undo last commit FAQ
How do I undo the last commit but keep the changes?
git reset --soft HEAD~1. This removes the last commit but leaves its changes staged, so you can re-commit them right away. For the changes to sit unstaged in your working tree instead, use git reset HEAD~1 (the default mode).
How do I undo the last commit and delete the changes?
git reset --hard HEAD~1. This removes the commit and discards its changes from your working tree. It's destructive - if you might need the work, use --soft instead, or recover later via git reflog.
What if I only need to fix the commit message?
git commit --amend. It reopens the last commit so you can edit its message (and re-stage files if needed) without creating a separate commit. Avoid amending a commit you've already pushed, since it rewrites history.

[P2] (from How to Undo the Last Git Commit (Every Case))
Questions people ask
How do I undo the last commit but keep my changes?
Run git reset --soft HEAD~1 to keep the changes staged, or git reset HEAD~1 to keep them as unstaged modifications. Both remove only the commit; your files are untouched. Use the soft form when you just want to re-commit with a different message or grouping, and the mixed form when you want to split the work into several smaller commits.
How do I undo a commit that is already pushed?
On a shared branch, run git revert HEAD and push the result. It adds a new commit that reverses the bad one, so nobody else's history breaks. Only on a branch nobody else uses should you git reset and then git push --force-with-lease, which refuses to overwrite the remote if someone pushed in the meantime.

[P3] (from Git Undo Last Commit - Keep or Discard Changes | Coddy)
Git: Undo the Last Commit
Last updated
To undo the most recent commit, decide what should happen to its changes. Keep them staged with git reset --soft HEAD~1, keep them unstaged with a plain git reset HEAD~1, or throw them away with git reset --hard HEAD~1. If the commit is only slightly wrong, git commit --amend fixes it in place. If it's already pushed, use git revert instead of rewriting history. To undo an older commit or several at once, see the git undo commit page.
Try these in the terminal playground - a real shell in your browser, nothing to install.

[P4] (from How to Undo the Last Git Commit (Every Case))
How to Undo the Last Git Commit (Every Case)
You committed too early, wrote a bad message, or included the wrong file. Here's the decision tree for undoing a Git commit safely, by what you actually want to keep.
Key takeaways
- To undo the last Git commit and keep the work staged, run git reset --soft HEAD~1; use git reset HEAD~1 to keep it unstaged, and git reset --hard HEAD~1 only to delete it.
- If the commit is already pushed to a shared branch, run git revert HEAD instead. git reflog recovers commits you reset away.
On this page
To undo the last commit and keep your changes, run git reset --soft HEAD~1 (changes stay staged) or git reset HEAD~1 (changes stay unstaged). To throw the work away, git reset --hard HEAD~1. If the commit is already pushed to a shared branch, use git revert HEAD instead.

[P5] (from Git Undo Last Commit: Keep Changes, Stay Safe)
Related on the site: Git Revert vs Reset: Which One Saves Your History?.
TL;DR: to undo the last commit but keep the changes, run git reset --soft HEAD~1 (changes stay staged) or git reset HEAD~1 (changes stay in your working tree). If the commit is already pushed, run git revert HEAD instead — it creates a new commit that undoes it without rewriting history. Those three commands cover almost every "I committed too early" moment. The rest of this guide walks through each case with copy-paste commands, explains the difference between --soft, --mixed and --hard, and shows how to recover if something goes wrong. Every command below works on any recent Git install on Linux, macOS or Windows.
How do I undo the last commit but keep the changes?

[P6] (from Git Undo Last Commit - Keep or Discard Changes | Coddy)
How do I undo the last commit after pushing it?
git revert HEAD. Revert creates a new commit that reverses the last one, leaving history intact - the safe choice for shared branches. Resetting a pushed commit forces everyone else to reconcile a rewritten branch.
Can I practice this online?
Yes. Open the terminal playground to run these commands in a real shell in your browser - nothing to install. Coddy's free interactive Git course also covers undoing changes step by step.

[P7] (from Git Undo Last Commit: Keep Changes, Stay Safe)
git revert HEAD
git push
Everyone who pulls simply gets a new commit that removes the old one's changes. No force-push, no broken colleagues. If you need to undo a run of commits, revert a range: git revert --no-commit HEAD~3..HEAD && git commit.
The alternative — git reset --hard HEAD~1 && git push --force-with-lease — is only acceptable on a branch nobody else builds on, and --force-with-lease (never plain --force) is the only safe form because it refuses if someone pushed in the meantime. Force-pushing shared branches is how teams lose commits and CI logs mysteriously stop matching anyone's checkout.
How do I undo the last commit but keep it around for later?
Sometimes the commit is good work at the wrong address — on the wrong branch, or too early. Instead of undoing it, move it:

[P8] (from How to Undo the Last Git Commit (Every Case))
git reset --soft HEAD~3    # undo last 3 commits, keep all their changes staged
git reset --hard HEAD~3    # undo last 3 commits and delete their changes
For pushed commits, revert a range instead:
git revert --no-commit HEAD~3..HEAD
git commit -m "revert the last three commits"
HEAD~3..HEAD covers the last three commits (the range excludes HEAD~3 itself). --no-commit stacks the reversals so you get one clean commit instead of three.
You reset too far and lost a commit
This is the part nobody tells you, and it's the reason reset is less scary than it looks. Git keeps a log of everywhere HEAD has been, even after a hard reset.
git reflog
You'll get a list like a1b2c3d HEAD@{1}: commit: the thing you thought you nuked. Find the hash of the commit you want back and either check it out or reset to it:

````

## Errors and warnings

(none)
