# how-git-undo

**Question:** How do I undo my last git commit but keep the changes?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1707 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 31.0.

## Queries

1. How do I undo my last git commit but keep the changes?
2. undo last git commit keep changes

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | undo last git commit keep changes | HTTPStatusError |  | 0.484 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | How do I undo my last git commit but keep the changes? | HTTPStatusError |  | 0.531 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | How do I undo my last git commit but keep the changes? | results | 6 | 0.969 |  |
| exa | undo last git commit keep changes | results | 6 | 0.969 |  |
| jina | How do I undo my last git commit but keep the changes? | results | 6 | 2.453 |  |
| jina | undo last git commit keep changes | results | 6 | 4.172 |  |
| wikipedia | How do I undo my last git commit but keep the changes? | results | 6 | 12.75 |  |
| wikipedia | undo last git commit keep changes | results | 6 | 18.906 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | graphite.com | Git undo last commit - Graphite |  | https://graphite.com/guides/git-undo-last-commit |
| 2 | read | github.com | How do I undo the last commit without losing changes? #169763 |  | https://github.com/orgs/community/discussions/169763 |
| 3 | blocked | stackoverflow.com | Can I delete (or undo) a git commit but keep the changes? | HTTP 403 | https://stackoverflow.com/questions/15772134/can-i-delete-or-undo-a-git-commit-but-keep-the-changes |
| 4 | read | stackoverflow.com | How to un-commit last un-pushed git commit without losing the changes |  (via search provider's copy) | https://stackoverflow.com/questions/19859486/how-to-un-commit-last-un-pushed-git-commit-without-losing-the-changes |
| 5 | read | en.wikipedia.org | Version control |  | https://en.wikipedia.org/wiki/Version_control |
| 6 | blocked | stackoverflow.com | How do you move a commit to the staging area in git? | HTTP 403 | https://stackoverflow.com/questions/7214039/how-do-you-move-a-commit-to-the-staging-area-in-git |
| 7 | read | git-scm.com | Git - git-reset Documentation |  | https://git-scm.com/docs/git-reset |
| 8 | read | en.wikipedia.org | Android version history |  | https://en.wikipedia.org/wiki/Android_version_history |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Git undo last commit (142 words)

https://graphite.com/guides/git-undo-last-commit  

````text
If you're using Git for version control, you might occasionally make a commit that you later want to undo. This is a common issue that can disrupt your Git operations if not handled correctly. Fortunately, Git provides several ways to undo the last commit, allowing you to keep your repository clean and your history accurate.
Step-by-Step Solution
Follow these steps to undo your last Git commit:
1. Check the commit you want to undo: Before you undo a commit, ensure you're undoing the correct one. Use the command git log to display the commit history. The most recent commit will be at the top.
git log
2. Undo the last commit but keep the changes: If you want to undo the commit but keep the changes in your working directory, use the git reset command with the --soft flag, followed by HEAD~.
````

### P2: How do I undo the last commit without losing changes? · community · Discussion #169763 (155 words)

https://github.com/orgs/community/discussions/169763  

````text
GitHub Community
How do I undo the last commit without losing changes? #169763
just committed but realized I need to edit some files before finalizing. How can I undo the last commit but keep my changes in the files?
      
      
          Answered by
          
            sherqo
          
      
      
        Aug 14, 2025 
      
    
Replies: 3 comments 1 reply
Just use this command in your terminal:
git reset --soft HEAD~1 
NOTES:
--soft keeps your changes staged (ready to commit again).
HEAD~1 means “the last commit.” and HEAD~2 means the commit before the last one
                  
                    0 replies
                  
                
      Answer selected by
        sherqo
You can undo the last commit but keep your changes staged with:
git reset --soft HEAD~1
Or keep changes unstaged (in working directory):
git reset --mixed HEAD~1
                  
                    0 replies
                  
                
there are 2 files in the commit, i only want to revert 1 of them
                  
                    1 reply
                  
                
  
    Sign up for free
    to join this conversation on GitHub.
    Already have an account?
    Sign in to comment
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

### P4: Git undo last commit (124 words)

https://graphite.com/guides/git-undo-last-commit  
Context: Troubleshooting

````text
- Don't try to undo a pushed commit: If you've already pushed your commit to a remote repository, undoing it locally won't remove it from the remote repository. Instead, you'll need to force push the undo, which can cause problems for other users. If you need to undo a pushed commit, consider using git revert instead, which creates a new commit that undoes the changes of the commit you want to discard.
FAQ
Q: What's the difference between git reset --soft HEAD~ and git reset --hard HEAD~?
A: git reset --soft HEAD~ undoes the last commit but leaves your changes in your working directory, so you can modify them and re-commit. git reset --hard HEAD~ discards the last commit and all associated changes permanently.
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

### P6: Git undo last commit (128 words)

https://graphite.com/guides/git-undo-last-commit  

````text
git reset --soft HEAD~
This command moves the HEAD pointer back by one commit, but it leaves your working directory and staging index as they were, so you can make additional changes and re-commit when ready.
3. Completely undo the last commit: If you want to completely discard the last commit—changes and all—use the git reset command with the --hard flag.
git reset --hard HEAD~
Use this command with caution, as it permanently discards the last commit's changes.
Use the Graphite CLI to manage Git commits
While Git is an incredibly useful tool, it has many shortcomings, particularly with rebasing, and managing stacked pull requests.
The Graphite CLI simplifies git, handles rebasing automatically, and allows you to create, submit, and stack pull requests right from the command line.
````

### P7: How to un-commit last un-pushed git commit without losing the changes (126 words)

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

### P8: Git (131 words)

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

## Prompt as sent

### System

````text
You answer a question from source passages, for a reader who wants to understand quickly. Today's date is 2026-12-17. Write in the language the question is written in.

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
[P1] (from Git undo last commit)
If you're using Git for version control, you might occasionally make a commit that you later want to undo. This is a common issue that can disrupt your Git operations if not handled correctly. Fortunately, Git provides several ways to undo the last commit, allowing you to keep your repository clean and your history accurate.
Step-by-Step Solution
Follow these steps to undo your last Git commit:
1. Check the commit you want to undo: Before you undo a commit, ensure you're undoing the correct one. Use the command git log to display the commit history. The most recent commit will be at the top.
git log
2. Undo the last commit but keep the changes: If you want to undo the commit but keep the changes in your working directory, use the git reset command with the --soft flag, followed by HEAD~.

[P2] (from How do I undo the last commit without losing changes? · community · Discussion #169763)
GitHub Community
How do I undo the last commit without losing changes? #169763
just committed but realized I need to edit some files before finalizing. How can I undo the last commit but keep my changes in the files?
      
      
          Answered by
          
            sherqo
          
      
      
        Aug 14, 2025 
      
    
Replies: 3 comments 1 reply
Just use this command in your terminal:
git reset --soft HEAD~1 
NOTES:
--soft keeps your changes staged (ready to commit again).
HEAD~1 means “the last commit.” and HEAD~2 means the commit before the last one
                  
                    0 replies
                  
                
      Answer selected by
        sherqo
You can undo the last commit but keep your changes staged with:
git reset --soft HEAD~1
Or keep changes unstaged (in working directory):
git reset --mixed HEAD~1
                  
                    0 replies
                  
                
there are 2 files in the commit, i only want to revert 1 of them
                  
                    1 reply
                  
                
  
    Sign up for free
    to join this conversation on GitHub.
    Already have an account?
    Sign in to comment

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

[P4] (from Git undo last commit; Troubleshooting)
- Don't try to undo a pushed commit: If you've already pushed your commit to a remote repository, undoing it locally won't remove it from the remote repository. Instead, you'll need to force push the undo, which can cause problems for other users. If you need to undo a pushed commit, consider using git revert instead, which creates a new commit that undoes the changes of the commit you want to discard.
FAQ
Q: What's the difference between git reset --soft HEAD~ and git reset --hard HEAD~?
A: git reset --soft HEAD~ undoes the last commit but leaves your changes in your working directory, so you can modify them and re-commit. git reset --hard HEAD~ discards the last commit and all associated changes permanently.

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

[P6] (from Git undo last commit)
git reset --soft HEAD~
This command moves the HEAD pointer back by one commit, but it leaves your working directory and staging index as they were, so you can make additional changes and re-commit when ready.
3. Completely undo the last commit: If you want to completely discard the last commit—changes and all—use the git reset command with the --hard flag.
git reset --hard HEAD~
Use this command with caution, as it permanently discards the last commit's changes.
Use the Graphite CLI to manage Git commits
While Git is an incredibly useful tool, it has many shortcomings, particularly with rebasing, and managing stacked pull requests.
The Graphite CLI simplifies git, handles rebasing automatically, and allows you to create, submit, and stack pull requests right from the command line.

[P7] (from How to un-commit last un-pushed git commit without losing the changes)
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

[P8] (from Git; index changes for these two files.  Your changes in working tree)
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

## Errors and warnings

- search tavily (undo last git commit keep changes): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (How do I undo my last git commit but keep the changes?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
