# how-git-undo

**Question:** How do I undo my last git commit but keep the changes?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1685 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 14.7.

## Queries

1. How do I undo my last git commit but keep the changes?
2. undo last git commit keep changes

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | undo last git commit keep changes | results | 6 | 0.954 |  |
| exa | undo last git commit keep changes | results | 6 | 1.125 |  |
| exa | How do I undo my last git commit but keep the changes? | results | 6 | 1.125 |  |
| tavily | How do I undo my last git commit but keep the changes? | results | 6 | 1.157 |  |
| tavily | undo last git commit keep changes | results | 6 | 1.329 |  |
| wikipedia | How do I undo my last git commit but keep the changes? | results | 6 | 1.532 |  |
| jina | How do I undo my last git commit but keep the changes? | results | 6 | 1.61 |  |
| jina | undo last git commit keep changes | results | 6 | 2.438 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | devopsness.com | How to Undo the Last Git Commit (Every Case) \| DevOpsNess |  | https://www.devopsness.com/blog/git-undo-last-commit |
| 2 | not needed | stackoverflow.com | Can I delete (or undo) a git commit but keep the changes? | trying the Internet Archive copy | https://stackoverflow.com/questions/15772134/can-i-delete-or-undo-a-git-commit-but-keep-the-changes |
| 3 | read | oneonic.com | How to Undo Recent Commits in Git: Complete Guide for Developers |  | https://oneonic.com/how-to-undo-the-most-recent-commits-in-git-a-complete-guide |
| 4 | read | stackoverflow.com | How to un-commit last un-pushed git commit without losing the changes |  (via search provider's copy) | https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes |
| 5 | read | en.wikipedia.org | Version control |  | https://en.wikipedia.org/wiki/Version_control |
| 6 | read | git-scm.com | Git - git-reset Documentation |  | https://git-scm.com/docs/git-reset |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: How to Undo the Last Git Commit (Every Case) (139 words)

https://www.devopsness.com/blog/git-undo-last-commit  

````text
Questions people ask
How do I undo the last commit but keep my changes?
Run git reset --soft HEAD~1 to keep the changes staged, or git reset HEAD~1 to keep them as unstaged modifications. Both remove only the commit; your files are untouched. Use the soft form when you just want to re-commit with a different message or grouping, and the mixed form when you want to split the work into several smaller commits.
How do I undo a commit that is already pushed?
On a shared branch, run git revert HEAD and push the result. It adds a new commit that reverses the bad one, so nobody else's history breaks. Only on a branch nobody else uses should you git reset and then git push --force-with-lease, which refuses to overwrite the remote if someone pushed in the meantime.
````

### P2: How to Undo the Last Git Commit (Every Case) (149 words)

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

### P3: How to un-commit last un-pushed git commit without losing the changes (129 words)

https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes  

````text
git push origin master

now if you want to have those changes as you local changes in your working copy ("so that your local copy keeps the changes made in that commit") - just revert the revert commit with --no-commit option:

git revert --no-commit 86b48ba (hash of the revert commit).

I've crafted a small example: https://github.com/Isantipov/git-revert/commits/master

### Answer by Sanka Sanjeeva (score: 56)

The easiest way to undo the last Git commit is to execute the git reset command with one of the below options

soft
hard
mixed

Let's assume you have added two commits and you want to undo the last commit
$ git log --oneline

45e6e13 (HEAD -> master) Second commit
eb14168 Initial commit

–soft option undo the last commit and preserve changes done to your files
````

### P4: How to Undo the Last Git Commit (Every Case) (144 words)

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

### P5: How to un-commit last un-pushed git commit without losing the changes (128 words)

https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes  

````text
$ git reset --soft HEAD~1

$ git status

On branch master
Changes to be committed:
 (use "git restore --staged <file>..." to unstage)
 modified: file.html

$ git log --oneline

eb14168 (HEAD -> master) Initial commit

–hard option undo the last commit and discard all changes in the working directory and index
$ git reset --hard HEAD~1

$ git status

nothing to commit, working tree clean

$ git log --oneline

eb14168 (HEAD -> master) Initial commit

--mixed option undo the last commit and keep changes in the working directory but NOT in the index
$ git reset --mixed HEAD~1

$ git status

On branch master
Changes not staged for commit:
 (use "git add <file>..." to update what will be committed)
 (use "git restore <file>..." to discard changes in working directory)
````

### P6: How to un-commit last un-pushed git commit without losing the changes (126 words)

https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes  

````text
# How to un-commit last un-pushed git commit without losing the changes

Tags: git

- Score: 1053
- Views: 735528
- Answers: 9
- Answered: yes
- Asked by: Mr. Boy (64822 rep)
- Asked: 2013-11-08
- Edited: 2017-05-31
- Site: stackoverflow

## Question

Is there a way to revert a commit so that my local copy keeps the changes made in that commit, but they become non-committed changes in my working copy? Rolling back a commit takes you to the previous commit - I want to keep the changes made but I committed them to the wrong branch.

This has not been pushed, only committed.

## Answers

### Answer by Isantipov (score: 1780 [ACCEPTED])

There are a lot of ways to do so, for example:
````

### P7: Git (131 words)

https://git-scm.com/docs/git-reset  
Context: index changes for these two files. Your changes in working tree

````text
- Undo a commit and redo
- $ git commit ... $ git reset --soft HEAD^ (1) $ edit (2) $ git commit -a -c ORIG_HEAD (3) 
  - This is most often done when you remembered what you just committed is incomplete, or you misspelled your commit message, or both. Leaves working tree as it was before "reset".
  - Make corrections to working tree files.
  - "reset" copies the old head to .git/ORIG_HEAD; redo the
commit by starting with its log message.  If you do not need to
edit the message further, you can give -C option instead.
See also the --amend option to git-commit[1].
- Undo a commit, making it a topic branch
- $ git branch topic/wip (1) $ git reset --hard HEAD~3 (2) $ git switch topic/wip (3)
````

### P8: Git (121 words)

https://git-scm.com/docs/git-reset  

````text
- You have made some commits, but realize they were premature
to be in the master branch.  You want to continue polishing
them in a topic branch, so create topic/wip branch off of the
current HEAD.
  - Rewind the master branch to get rid of those three commits.
  - Switch to topic/wip branch and keep working.
- Undo commits permanently
- $ git commit ... $ git reset --hard HEAD~3 (1) 
  - The last three commits (HEAD, HEAD^, and HEAD~2) were bad
and you do not want to ever see them again.  Do not do this if
you have already given these commits to somebody else.  (See the
"RECOVERING FROM UPSTREAM REBASE" section in git-rebase[1]
for the implications of doing so.)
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
[P1] (from How to Undo the Last Git Commit (Every Case))
Questions people ask
How do I undo the last commit but keep my changes?
Run git reset --soft HEAD~1 to keep the changes staged, or git reset HEAD~1 to keep them as unstaged modifications. Both remove only the commit; your files are untouched. Use the soft form when you just want to re-commit with a different message or grouping, and the mixed form when you want to split the work into several smaller commits.
How do I undo a commit that is already pushed?
On a shared branch, run git revert HEAD and push the result. It adds a new commit that reverses the bad one, so nobody else's history breaks. Only on a branch nobody else uses should you git reset and then git push --force-with-lease, which refuses to overwrite the remote if someone pushed in the meantime.

[P2] (from How to Undo the Last Git Commit (Every Case))
How to Undo the Last Git Commit (Every Case)
You committed too early, wrote a bad message, or included the wrong file. Here's the decision tree for undoing a Git commit safely, by what you actually want to keep.
Key takeaways
- To undo the last Git commit and keep the work staged, run git reset --soft HEAD~1; use git reset HEAD~1 to keep it unstaged, and git reset --hard HEAD~1 only to delete it.
- If the commit is already pushed to a shared branch, run git revert HEAD instead. git reflog recovers commits you reset away.
On this page
To undo the last commit and keep your changes, run git reset --soft HEAD~1 (changes stay staged) or git reset HEAD~1 (changes stay unstaged). To throw the work away, git reset --hard HEAD~1. If the commit is already pushed to a shared branch, use git revert HEAD instead.

[P3] (from How to un-commit last un-pushed git commit without losing the changes)
git push origin master

now if you want to have those changes as you local changes in your working copy ("so that your local copy keeps the changes made in that commit") - just revert the revert commit with --no-commit option:

git revert --no-commit 86b48ba (hash of the revert commit).

I've crafted a small example: https://github.com/Isantipov/git-revert/commits/master

### Answer by Sanka Sanjeeva (score: 56)

The easiest way to undo the last Git commit is to execute the git reset command with one of the below options

soft
hard
mixed

Let's assume you have added two commits and you want to undo the last commit
$ git log --oneline

45e6e13 (HEAD -> master) Second commit
eb14168 Initial commit

–soft option undo the last commit and preserve changes done to your files

[P4] (from How to Undo the Last Git Commit (Every Case))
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

[P5] (from How to un-commit last un-pushed git commit without losing the changes)
$ git reset --soft HEAD~1

$ git status

On branch master
Changes to be committed:
 (use "git restore --staged <file>..." to unstage)
 modified: file.html

$ git log --oneline

eb14168 (HEAD -> master) Initial commit

–hard option undo the last commit and discard all changes in the working directory and index
$ git reset --hard HEAD~1

$ git status

nothing to commit, working tree clean

$ git log --oneline

eb14168 (HEAD -> master) Initial commit

--mixed option undo the last commit and keep changes in the working directory but NOT in the index
$ git reset --mixed HEAD~1

$ git status

On branch master
Changes not staged for commit:
 (use "git add <file>..." to update what will be committed)
 (use "git restore <file>..." to discard changes in working directory)

[P6] (from How to un-commit last un-pushed git commit without losing the changes)
# How to un-commit last un-pushed git commit without losing the changes

Tags: git

- Score: 1053
- Views: 735528
- Answers: 9
- Answered: yes
- Asked by: Mr. Boy (64822 rep)
- Asked: 2013-11-08
- Edited: 2017-05-31
- Site: stackoverflow

## Question

Is there a way to revert a commit so that my local copy keeps the changes made in that commit, but they become non-committed changes in my working copy? Rolling back a commit takes you to the previous commit - I want to keep the changes made but I committed them to the wrong branch.

This has not been pushed, only committed.

## Answers

### Answer by Isantipov (score: 1780 [ACCEPTED])

There are a lot of ways to do so, for example:

[P7] (from Git; index changes for these two files.  Your changes in working tree)
- Undo a commit and redo
- $ git commit ... $ git reset --soft HEAD^ (1) $ edit (2) $ git commit -a -c ORIG_HEAD (3) 
  - This is most often done when you remembered what you just committed is incomplete, or you misspelled your commit message, or both. Leaves working tree as it was before "reset".
  - Make corrections to working tree files.
  - "reset" copies the old head to .git/ORIG_HEAD; redo the
commit by starting with its log message.  If you do not need to
edit the message further, you can give -C option instead.
See also the --amend option to git-commit[1].
- Undo a commit, making it a topic branch
- $ git branch topic/wip (1) $ git reset --hard HEAD~3 (2) $ git switch topic/wip (3)

[P8] (from Git)
- You have made some commits, but realize they were premature
to be in the master branch.  You want to continue polishing
them in a topic branch, so create topic/wip branch off of the
current HEAD.
  - Rewind the master branch to get rid of those three commits.
  - Switch to topic/wip branch and keep working.
- Undo commits permanently
- $ git commit ... $ git reset --hard HEAD~3 (1) 
  - The last three commits (HEAD, HEAD^, and HEAD~2) were bad
and you do not want to ever see them again.  Do not do this if
you have already given these commits to somebody else.  (See the
"RECOVERING FROM UPSTREAM REBASE" section in git-rebase[1]
for the implications of doing so.)

````

## Errors and warnings

(none)
