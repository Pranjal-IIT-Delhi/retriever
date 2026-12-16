# how-venv

**Question:** How do I create a Python virtual environment with venv?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1585 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 13.0.

## Queries

1. How do I create a Python virtual environment with venv?
2. create Python virtual environment venv

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | create Python virtual environment venv | empty | 0 | 0.891 |  |
| wikipedia | How do I create a Python virtual environment with venv? | empty | 0 | 1.281 |  |
| exa | create Python virtual environment venv | results | 6 | 1.547 |  |
| exa | How do I create a Python virtual environment with venv? | results | 6 | 1.609 |  |
| tavily | create Python virtual environment venv | results | 6 | 1.641 |  |
| tavily | How do I create a Python virtual environment with venv? | results | 6 | 1.797 |  |
| jina | How do I create a Python virtual environment with venv? | results | 6 | 2.75 |  |
| jina | create Python virtual environment venv | results | 6 | 3.031 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | docs.python.org | venv — Creation of virtual environments — Python 3.11.18 documentation |  | https://docs.python.org/3.11/library/venv.html#how-venvs-work |
| 2 | duplicate | docs.python.org | venv — Creation of virtual environments — Python 3.7.17 documentation | same page as https://docs.python.org/3.11/library/venv.html#how-venvs-work | https://docs.python.org/3.7/library/venv.html |
| 3 | read | w3schools.com | Python Virtual Environment - venv |  | https://www.w3schools.com/python/python_virtualenv.asp |
| 4 | read | huggingface.co | louiecerv/hf_hub_api_demo · To create a **virtual environment (venv)** using **Python 3.11** or older |  | https://huggingface.co/spaces/louiecerv/hf_hub_api_demo/discussions/1 |
| 5 | duplicate | docs.python.org | venv — Creation of virtual environments | same page as https://docs.python.org/3.11/library/venv.html#how-venvs-work | https://docs.python.org/3/library/venv.html |
| 6 | read | packaging.python.org | Install packages in a virtual environment using pip and venv - Python Packaging User Guide |  | https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/ |
| 7 | read | arch.jhu.edu | Creating a Python virtual environment |  | https://www.arch.jhu.edu/python-virtual-environments/ |
| 8 | read | docs.python.org | 12. Virtual Environments and Packages — Python 3.15.3 documentation |  | https://docs.python.org/3/tutorial/venv.html |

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

### P2: venv — Creation of virtual environments (128 words)

https://docs.python.org/3.11/library/venv.html#how-venvs-work  

````text
Creation of virtual environments is done by executing the
command venv:
python -m venv /path/to/new/virtual/environment
Running this command creates the target directory (creating any parent
directories that don’t exist already) and places a pyvenv.cfg file in it
with a home key pointing to the Python installation from which the command
was run (a common name for the target directory is .venv).  It also creates
a bin (or Scripts on Windows) subdirectory containing a copy/symlink
of the Python binary/binaries (as appropriate for the platform or arguments
used at environment creation time). It also creates an (initially empty)
lib/pythonX.Y/site-packages subdirectory (on Windows, this is
Lib\site-packages). If an existing directory is specified, it will be
re-used.
Changed in version 3.5: The use of venv is now recommended for creating virtual environments.
````

### P3: Python Virtual Environments (129 words)

https://www.arch.jhu.edu/python-virtual-environments/  

````text
- ARCH
- Short Tutorials
- Python Virtual Environments
Python Virtual Environments
Creating a Python virtual environment
Here’s an example of how to create a virtual Python environment using the built-in venv module in Python 3:
- Open your terminal or command prompt and navigate to the directory where you want to create the virtual environment.
- Enter the following command to create a new virtual environment:
				
					module load python/3.8.6
python3 -m venv myenv 
				
			
		
This will create a new virtual environment named myenv in the current directory.
- Activate the virtual environment by running the appropriate command for your operating system:
				
					source myenv/bin/activate 
				
			
		
- Once the virtual environment is activated, you can install any Python packages you need using pip. For example, to install the numpy package, simply run:
````

### P4: Install packages in a virtual environment using pip and venv¶ (120 words)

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

### P6: venv — Creation of virtual environments (158 words)

https://docs.python.org/3.11/library/venv.html#how-venvs-work  

````text
venv — Creation of virtual environments¶
New in version 3.3.
Source code: Lib/venv/
The venv module supports creating lightweight “virtual environments”,
each with their own independent set of Python packages installed in
their site directories.
A virtual environment is created on top of an existing
Python installation, known as the virtual environment’s “base” Python, and may
optionally be isolated from the packages in the base environment,
so only those explicitly installed in the virtual environment are available.
When used from within a virtual environment, common installation tools such as pip will install Python packages into a virtual environment without needing to be told to do so explicitly.
A virtual environment is (amongst other things):
- Used to contain a specific Python interpreter and software libraries and binaries which are needed to support a project (library or application). These are by default isolated from software in other virtual environments and Python interpreters and libraries installed in the operating system.
````

### P7: Install packages in a virtual environment using pip and venv¶ (134 words)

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

### P8: 12. Virtual Environments and Packages (128 words)

https://docs.python.org/3/tutorial/venv.html  

````text
Different applications can then use different virtual environments. To resolve the earlier example of conflicting requirements, application A can have its own virtual environment with version 1.0 installed while application B has another virtual environment with version 2.0. If application B requires a library be upgraded to version 3.0, this will not affect application A’s environment.
12.2. Creating Virtual Environments¶
The module used to create and manage virtual environments is called
venv.  venv will install the Python version from which
the command was run (as reported by the --version option).
For instance, executing the command with python3.12 will install
version 3.12.
To create a virtual environment, decide upon a directory where you want to
place it, and run the venv module as a script with the directory path:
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

[P2] (from venv — Creation of virtual environments)
Creation of virtual environments is done by executing the
command venv:
python -m venv /path/to/new/virtual/environment
Running this command creates the target directory (creating any parent
directories that don’t exist already) and places a pyvenv.cfg file in it
with a home key pointing to the Python installation from which the command
was run (a common name for the target directory is .venv).  It also creates
a bin (or Scripts on Windows) subdirectory containing a copy/symlink
of the Python binary/binaries (as appropriate for the platform or arguments
used at environment creation time). It also creates an (initially empty)
lib/pythonX.Y/site-packages subdirectory (on Windows, this is
Lib\site-packages). If an existing directory is specified, it will be
re-used.
Changed in version 3.5: The use of venv is now recommended for creating virtual environments.

[P3] (from Python Virtual Environments)
- ARCH
- Short Tutorials
- Python Virtual Environments
Python Virtual Environments
Creating a Python virtual environment
Here’s an example of how to create a virtual Python environment using the built-in venv module in Python 3:
- Open your terminal or command prompt and navigate to the directory where you want to create the virtual environment.
- Enter the following command to create a new virtual environment:
				
					module load python/3.8.6
python3 -m venv myenv 
				
			
		
This will create a new virtual environment named myenv in the current directory.
- Activate the virtual environment by running the appropriate command for your operating system:
				
					source myenv/bin/activate 
				
			
		
- Once the virtual environment is activated, you can install any Python packages you need using pip. For example, to install the numpy package, simply run:

[P4] (from Install packages in a virtual environment using pip and venv¶)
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
New in version 3.3.
Source code: Lib/venv/
The venv module supports creating lightweight “virtual environments”,
each with their own independent set of Python packages installed in
their site directories.
A virtual environment is created on top of an existing
Python installation, known as the virtual environment’s “base” Python, and may
optionally be isolated from the packages in the base environment,
so only those explicitly installed in the virtual environment are available.
When used from within a virtual environment, common installation tools such as pip will install Python packages into a virtual environment without needing to be told to do so explicitly.
A virtual environment is (amongst other things):
- Used to contain a specific Python interpreter and software libraries and binaries which are needed to support a project (library or application). These are by default isolated from software in other virtual environments and Python interpreters and libraries installed in the operating system.

[P7] (from Install packages in a virtual environment using pip and venv¶)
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

[P8] (from 12. Virtual Environments and Packages)
Different applications can then use different virtual environments. To resolve the earlier example of conflicting requirements, application A can have its own virtual environment with version 1.0 installed while application B has another virtual environment with version 2.0. If application B requires a library be upgraded to version 3.0, this will not affect application A’s environment.
12.2. Creating Virtual Environments¶
The module used to create and manage virtual environments is called
venv.  venv will install the Python version from which
the command was run (as reported by the --version option).
For instance, executing the command with python3.12 will install
version 3.12.
To create a virtual environment, decide upon a directory where you want to
place it, and run the venv module as a script with the directory path:

````

## Errors and warnings

(none)
