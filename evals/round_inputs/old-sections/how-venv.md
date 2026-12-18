# how-venv

**Question:** How do I create a Python virtual environment with venv?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1542 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 23.6.

## Queries

1. How do I create a Python virtual environment with venv?
2. create Python virtual environment venv

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | How do I create a Python virtual environment with venv? | results | 6 | 1.031 |  |
| tavily | create Python virtual environment venv | HTTPStatusError |  | 1.047 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | How do I create a Python virtual environment with venv? | HTTPStatusError |  | 1.047 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | create Python virtual environment venv | results | 6 | 1.406 |  |
| jina | How do I create a Python virtual environment with venv? | results | 6 | 1.766 |  |
| jina | create Python virtual environment venv | results | 6 | 3.734 |  |
| wikipedia | How do I create a Python virtual environment with venv? | empty | 0 | 12.703 |  |
| wikipedia | create Python virtual environment venv | empty | 0 | 18.609 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | w3schools.com | Python Virtual Environment - venv |  | https://www.w3schools.com/python/python_virtualenv.asp |
| 2 | read | docs.python.org | venv — Creation of virtual environments |  | https://docs.python.org/3/library/venv.html |
| 3 | read | realpython.com | Python Virtual Environments: A Primer – Real Python |  | https://realpython.com/python-virtual-environments-a-primer/ |
| 4 | read | packaging.python.org | Install packages in a virtual environment using pip and venv - Python Packaging User Guide |  | https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/ |
| 5 | read | stackoverflow.com | How can I create a virtual environment with Python 3? |  (via search provider's copy) | https://stackoverflow.com/questions/43069780/how-can-i-create-a-virtual-environment-with-python-3 |
| 6 | read | docs.python.org | 12. Virtual Environments and Packages — Python 3.15.3 documentation |  | https://docs.python.org/3/tutorial/venv.html |
| 7 | read | packaging.python.org | Installing Packages - Python Packaging User Guide |  | https://packaging.python.org/en/latest/tutorials/installing-packages/ |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Python Virtual Environment - venv (121 words)

https://www.w3schools.com/python/python_virtualenv.asp  

````text
Creating a Virtual Environment
Python has the built-in venv module for creating virtual environments.
To create a virtual environment on your computer, open the command prompt, and navigate to the folder where you want to create your project, then type this command:
Example
Run this command to create a virtual environment named myfirstproject:
C:\Users\Your Name> python -m venv myfirstproject
$ python -m venv myfirstproject
This will set up a virtual environment, and create a folder named "myfirstproject" with subfolders and files, like this:
Result
The file/folder structure will look like this:
myfirstproject
Include
Lib
Scripts
.gitignore
pyvenv.cfg
Activate Virtual Environment
To use the virtual environment, you have to activate it with this command:
Example
Activate the virtual environment:
C:\Users\Your Name> myfirstproject\Scripts\activate
````

### P2: Python Virtual Environments: A Primer – Real Python (136 words)

https://realpython.com/python-virtual-environments-a-primer/  

````text
Creating a Python virtual environment allows you to manage dependencies separately for different projects, preventing conflicts and maintaining cleaner setups. With Python’s venv module, you can create isolated environments that use different versions of libraries or Python itself. This tutorial guides you through creating, activating, and managing these environments efficiently.
By the end of this tutorial, you’ll understand that:
- Python virtual environments provide lightweight and isolated Python development environments.
- You can use Python’s venv module to manage dependencies independently for each project.
- You create and set up a venv in Python using the command python -m venv path/to/venv/.
- You refer to a virtual environment by the folder name that you used when creating the venv.
- You activate a venv on Windows with venv\Scripts\activate, and on macOS and Linux with source venv/bin/activate.
````

### P3: Install packages in a virtual environment using pip and venv¶ (120 words)

https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/  

````text
Create and Use Virtual Environments¶
Create a new virtual environment¶
venv (for Python 3) allows you to manage separate package installations for different projects. It creates a “virtual” isolated Python installation. When you switch projects, you can create a new virtual environment which is isolated from other virtual environments. You benefit from the virtual environment since packages can be installed confidently and will not interfere with another project’s environment.
Tip
It is recommended to use a virtual environment when working with third party packages.
To create a virtual environment, go to your project’s directory and run the
following command. This will create a new virtual environment in a local folder
named .venv:
python3 -m venv .venv
py -m venv .venv
````

### P4: Python Virtual Environments: A Primer – Real Python (139 words)

https://realpython.com/python-virtual-environments-a-primer/  

````text
it’s best to first create a virtual environment:
This command creates a new virtual environment named venv using Python’s built-in venv module. The first venv that you use in the command specifies the module, and the second venv/ sets the name for your virtual environment. You could name it differently, but calling it venv is a good practice for consistency.
Activate It
Great! Your project now has its own virtual environment. Generally, before you start to use it, you’ll activate the environment by executing a script that comes with the installation:
Before you run this command, make sure that you’re in the folder containing the virtual environment you just created. If you’ve named your virtual environment something other than venv, then you’ll have to use that name in the path instead of venv when you source the activation script.
````

### P5: Install packages in a virtual environment using pip and venv¶ (123 words)

https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/  

````text
The second argument is the location to create the virtual environment. Generally, you
can just create this in your project and call it .venv.
venv will create a virtual Python installation in the .venv folder.
Note
You should exclude your virtual environment directory from your version
control system using .gitignore or similar.
Activate a virtual environment¶
Before you can start installing or using packages in your virtual environment you’ll
need to activate it. Activating a virtual environment will put the
virtual environment-specific python and pip executables into your
shell’s PATH.
source .venv/bin/activate
.venv\Scripts\activate
To confirm the virtual environment is activated, check the location of your Python interpreter:
which python
where python
While the virtual environment is active, the above command will output a
````

### P6: venv — Creation of virtual environments (126 words)

https://docs.python.org/3/library/venv.html  

````text
venv — Creation of virtual environments¶
Added in version 3.3.
Source code: Lib/venv/
The venv module supports creating lightweight “virtual environments”,
each with their own independent set of Python packages installed in
their site directories.
A virtual environment is created on top of an existing
Python installation, known as the virtual environment’s “base” Python, and by
default is isolated from the packages in the base environment,
so that only those explicitly installed in the virtual environment are
available. See Virtual Environments and site’s
virtual environments documentation
for more information.
When used from within a virtual environment, common installation tools such as pip will install Python packages into a virtual environment without needing to be told to do so explicitly.
A virtual environment is (amongst other things):
````

### P7: Python Virtual Environments: A Primer – Real Python (145 words)

https://realpython.com/python-virtual-environments-a-primer/  

````text
If you like the Real Python Podcast, then you can listen to the episodes Launching Python, Virtual Environments, and Locking Dependencies and Virtual Environment Structure & Surveying the Packaging Ecosystem, both with Brett Cannon, for an audio-guided tour on how virtual environments work.
It Copies Structure and Files
When you create a virtual environment using venv, the module re-creates the file and folder structure of a standard Python installation on your operating system. Python also copies or symlinks into that folder structure the Python executable with which you’ve called venv:
If you locate your system-wide Python installation on your operating system and inspect the folder structure there, then you’ll see that your virtual environment resembles that structure.
You can find the base Python installation that your virtual environment is based on by navigating to the path you can find under the home key in pyvenv.cfg.
````

### P8: Install packages in a virtual environment using pip and venv¶ (134 words)

https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/  

````text
filepath that includes the .venv directory, by ending with the following:
.venv/bin/python
.venv\Scripts\python
While a virtual environment is activated, pip will install packages into that specific environment. This enables you to import and use packages in your Python application.
Deactivate a virtual environment¶
If you want to switch projects or leave your virtual environment,
deactivate the environment:
deactivate
Note
Closing your shell will deactivate the virtual environment. If you open a new shell window and want to use the virtual environment, reactivate it.
Reactivate a virtual environment¶
If you want to reactivate an existing virtual environment, follow the same instructions about activating a virtual environment. There’s no need to create a new virtual environment.
Prepare pip¶
pip is the reference Python package manager. It’s used to install and update packages into a virtual environment.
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
How do I create a Python virtual environment with venv?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Python Virtual Environment - venv)
Creating a Virtual Environment
Python has the built-in venv module for creating virtual environments.
To create a virtual environment on your computer, open the command prompt, and navigate to the folder where you want to create your project, then type this command:
Example
Run this command to create a virtual environment named myfirstproject:
C:\Users\Your Name> python -m venv myfirstproject
$ python -m venv myfirstproject
This will set up a virtual environment, and create a folder named "myfirstproject" with subfolders and files, like this:
Result
The file/folder structure will look like this:
myfirstproject
Include
Lib
Scripts
.gitignore
pyvenv.cfg
Activate Virtual Environment
To use the virtual environment, you have to activate it with this command:
Example
Activate the virtual environment:
C:\Users\Your Name> myfirstproject\Scripts\activate

[P2] (from Python Virtual Environments: A Primer – Real Python)
Creating a Python virtual environment allows you to manage dependencies separately for different projects, preventing conflicts and maintaining cleaner setups. With Python’s venv module, you can create isolated environments that use different versions of libraries or Python itself. This tutorial guides you through creating, activating, and managing these environments efficiently.
By the end of this tutorial, you’ll understand that:
- Python virtual environments provide lightweight and isolated Python development environments.
- You can use Python’s venv module to manage dependencies independently for each project.
- You create and set up a venv in Python using the command python -m venv path/to/venv/.
- You refer to a virtual environment by the folder name that you used when creating the venv.
- You activate a venv on Windows with venv\Scripts\activate, and on macOS and Linux with source venv/bin/activate.

[P3] (from Install packages in a virtual environment using pip and venv¶)
Create and Use Virtual Environments¶
Create a new virtual environment¶
venv (for Python 3) allows you to manage separate package installations for different projects. It creates a “virtual” isolated Python installation. When you switch projects, you can create a new virtual environment which is isolated from other virtual environments. You benefit from the virtual environment since packages can be installed confidently and will not interfere with another project’s environment.
Tip
It is recommended to use a virtual environment when working with third party packages.
To create a virtual environment, go to your project’s directory and run the
following command. This will create a new virtual environment in a local folder
named .venv:
python3 -m venv .venv
py -m venv .venv

[P4] (from Python Virtual Environments: A Primer – Real Python)
it’s best to first create a virtual environment:
This command creates a new virtual environment named venv using Python’s built-in venv module. The first venv that you use in the command specifies the module, and the second venv/ sets the name for your virtual environment. You could name it differently, but calling it venv is a good practice for consistency.
Activate It
Great! Your project now has its own virtual environment. Generally, before you start to use it, you’ll activate the environment by executing a script that comes with the installation:
Before you run this command, make sure that you’re in the folder containing the virtual environment you just created. If you’ve named your virtual environment something other than venv, then you’ll have to use that name in the path instead of venv when you source the activation script.

[P5] (from Install packages in a virtual environment using pip and venv¶)
The second argument is the location to create the virtual environment. Generally, you
can just create this in your project and call it .venv.
venv will create a virtual Python installation in the .venv folder.
Note
You should exclude your virtual environment directory from your version
control system using .gitignore or similar.
Activate a virtual environment¶
Before you can start installing or using packages in your virtual environment you’ll
need to activate it. Activating a virtual environment will put the
virtual environment-specific python and pip executables into your
shell’s PATH.
source .venv/bin/activate
.venv\Scripts\activate
To confirm the virtual environment is activated, check the location of your Python interpreter:
which python
where python
While the virtual environment is active, the above command will output a

[P6] (from venv — Creation of virtual environments)
venv — Creation of virtual environments¶
Added in version 3.3.
Source code: Lib/venv/
The venv module supports creating lightweight “virtual environments”,
each with their own independent set of Python packages installed in
their site directories.
A virtual environment is created on top of an existing
Python installation, known as the virtual environment’s “base” Python, and by
default is isolated from the packages in the base environment,
so that only those explicitly installed in the virtual environment are
available. See Virtual Environments and site’s
virtual environments documentation
for more information.
When used from within a virtual environment, common installation tools such as pip will install Python packages into a virtual environment without needing to be told to do so explicitly.
A virtual environment is (amongst other things):

[P7] (from Python Virtual Environments: A Primer – Real Python)
If you like the Real Python Podcast, then you can listen to the episodes Launching Python, Virtual Environments, and Locking Dependencies and Virtual Environment Structure & Surveying the Packaging Ecosystem, both with Brett Cannon, for an audio-guided tour on how virtual environments work.
It Copies Structure and Files
When you create a virtual environment using venv, the module re-creates the file and folder structure of a standard Python installation on your operating system. Python also copies or symlinks into that folder structure the Python executable with which you’ve called venv:
If you locate your system-wide Python installation on your operating system and inspect the folder structure there, then you’ll see that your virtual environment resembles that structure.
You can find the base Python installation that your virtual environment is based on by navigating to the path you can find under the home key in pyvenv.cfg.

[P8] (from Install packages in a virtual environment using pip and venv¶)
filepath that includes the .venv directory, by ending with the following:
.venv/bin/python
.venv\Scripts\python
While a virtual environment is activated, pip will install packages into that specific environment. This enables you to import and use packages in your Python application.
Deactivate a virtual environment¶
If you want to switch projects or leave your virtual environment,
deactivate the environment:
deactivate
Note
Closing your shell will deactivate the virtual environment. If you open a new shell window and want to use the virtual environment, reactivate it.
Reactivate a virtual environment¶
If you want to reactivate an existing virtual environment, follow the same instructions about activating a virtual environment. There’s no need to create a new virtual environment.
Prepare pip¶
pip is the reference Python package manager. It’s used to install and update packages into a virtual environment.

````

## Errors and warnings

- search tavily (create Python virtual environment venv): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (How do I create a Python virtual environment with venv?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
