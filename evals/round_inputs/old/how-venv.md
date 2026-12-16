# how-venv

**Question:** How do I create a Python virtual environment with venv?

Category: howto · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1665 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 7.4.

## Queries

1. How do I create a Python virtual environment with venv?
2. create Python virtual environment venv

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | create Python virtual environment venv | empty | 0 | 0.906 |  |
| tavily | How do I create a Python virtual environment with venv? | results | 6 | 1.109 |  |
| wikipedia | How do I create a Python virtual environment with venv? | empty | 0 | 1.297 |  |
| exa | How do I create a Python virtual environment with venv? | results | 6 | 1.391 |  |
| jina | How do I create a Python virtual environment with venv? | results | 6 | 1.547 |  |
| exa | create Python virtual environment venv | results | 6 | 1.953 |  |
| tavily | create Python virtual environment venv | results | 6 | 2.094 |  |
| jina | create Python virtual environment venv | results | 6 | 2.672 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | linkedin.com | Creating a Python Virtual Environment with venv |  | https://www.linkedin.com/pulse/creating-python-virtual-environment-venv-matthew-schafer-ry8df |
| 2 | read | geeksforgeeks.org | How to Create a Python Virtual Environment(Step-by-Step Guide) - GeeksforGeeks |  | https://www.geeksforgeeks.org/create-virtual-environment-using-venv-python |
| 3 | read | docs.python.org | venv — Creation of virtual environments — Python 3.11.18 documentation |  | https://docs.python.org/3.11/library/venv.html#how-venvs-work |
| 4 | duplicate | docs.python.org | venv — Creation of virtual environments | same page as https://docs.python.org/3.11/library/venv.html#how-venvs-work | https://docs.python.org/3/library/venv.html |
| 5 | read | huggingface.co | louiecerv/hf_hub_api_demo · To create a **virtual environment (venv)** using **Python 3.11** or older |  | https://huggingface.co/spaces/louiecerv/hf_hub_api_demo/discussions/1 |
| 6 | read | packaging.python.org | Install packages in a virtual environment using pip and venv - Python Packaging User Guide |  | https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/ |
| 7 | not needed | arch.jhu.edu | Creating a Python virtual environment |  | https://www.arch.jhu.edu/python-virtual-environments/ |
| 8 | blocked | stackoverflow.com | How can I create a virtual environment with Python 3? | HTTP 403 | https://stackoverflow.com/questions/43069780/how-can-i-create-a-virtual-environment-with-python-3 |
| 9 | not needed | docs.python.org | 12. Virtual Environments and Packages — Python 3.15.3 documentation |  | https://docs.python.org/3/tutorial/venv.html |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: How to Create a Python Virtual Environment(Step-by-Step Guide) - GeeksforGeeks (151 words)

https://www.geeksforgeeks.org/create-virtual-environment-using-venv-python  

````text
Create a Virtual Environment Using venv
To create a virtual environment, you can use the venv module, which is included in the Python standard library.
Steps to Create a Virtual Environment
1. Open a Terminal or Command Prompt:
Depending on your operating system, you can use the terminal (macOS/Linux) or Command Prompt (Windows).
2. Navigate to Your Project Directory:
Use the cd command to change the directory to your project's folder. For example:
cd path/to/your/project
3. Create the Virtual Environment:
Use the python -m venv command followed by the name you want to give to your virtual environment. It's common to name the environment venv or env.
To create a virtualenv use the following command:
python -m venv venv
After running this command, a directory named venv will be created. This is where Python packages will be installed. To list the files in the folder type below command in the terminal:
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

### P4: Creating a Python Virtual Environment with venv (133 words)

https://www.linkedin.com/pulse/creating-python-virtual-environment-venv-matthew-schafer-ry8df  

````text
Creating a Python Virtual Environment with venv
A virtual environment in Python is a self-contained directory that contains a specific Python version and related dependencies. This environment is separate from your system-wide Python installation, allowing for better project management and dependency control.
Why Use a Virtual Environment?
1. Dependency Isolation:
Each project can have its own set of libraries and dependencies, ensuring that they do not conflict with libraries from other projects. This isolation prevents version conflicts, where one project might require an older or newer version of the same library than another project.
2. Reproducibility:
By isolating dependencies, a virtual environment ensures that your project behaves the same on different machines or environments. It allows others (or future you) to replicate the exact setup you had when the project was initially developed.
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

### P8: venv — Creation of virtual environments (121 words)

https://docs.python.org/3.11/library/venv.html#how-venvs-work  

````text
Deprecated since version 3.6: pyvenv was the recommended tool for creating virtual environments for
Python 3.3 and 3.4, and is
deprecated in Python 3.6.
On Windows, invoke the venv command as follows:
c:\>c:\Python35\python -m venv c:\path\to\myenv
Alternatively, if you configured the PATH and PATHEXT variables for
your Python installation:
c:\>python -m venv c:\path\to\myenv
The command, if run with -h, will show the available options:
usage: venv [-h] [--system-site-packages] [--symlinks | --copies] [--clear]
            [--upgrade] [--without-pip] [--prompt PROMPT] [--upgrade-deps]
            ENV_DIR [ENV_DIR ...]
Creates virtual Python environments in one or more target directories.
positional arguments:
  ENV_DIR               A directory to create the environment in.
optional arguments:
  -h, --help            show this help message and exit
  --system-site-packages
                        Give the virtual environment access to the system
                        site-packages dir.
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
[P1] (from How to Create a Python Virtual Environment(Step-by-Step Guide) - GeeksforGeeks)
Create a Virtual Environment Using venv
To create a virtual environment, you can use the venv module, which is included in the Python standard library.
Steps to Create a Virtual Environment
1. Open a Terminal or Command Prompt:
Depending on your operating system, you can use the terminal (macOS/Linux) or Command Prompt (Windows).
2. Navigate to Your Project Directory:
Use the cd command to change the directory to your project's folder. For example:
cd path/to/your/project
3. Create the Virtual Environment:
Use the python -m venv command followed by the name you want to give to your virtual environment. It's common to name the environment venv or env.
To create a virtualenv use the following command:
python -m venv venv
After running this command, a directory named venv will be created. This is where Python packages will be installed. To list the files in the folder type below command in the terminal:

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

[P4] (from Creating a Python Virtual Environment with venv)
Creating a Python Virtual Environment with venv
A virtual environment in Python is a self-contained directory that contains a specific Python version and related dependencies. This environment is separate from your system-wide Python installation, allowing for better project management and dependency control.
Why Use a Virtual Environment?
1. Dependency Isolation:
Each project can have its own set of libraries and dependencies, ensuring that they do not conflict with libraries from other projects. This isolation prevents version conflicts, where one project might require an older or newer version of the same library than another project.
2. Reproducibility:
By isolating dependencies, a virtual environment ensures that your project behaves the same on different machines or environments. It allows others (or future you) to replicate the exact setup you had when the project was initially developed.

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

[P8] (from venv — Creation of virtual environments)
Deprecated since version 3.6: pyvenv was the recommended tool for creating virtual environments for
Python 3.3 and 3.4, and is
deprecated in Python 3.6.
On Windows, invoke the venv command as follows:
c:\>c:\Python35\python -m venv c:\path\to\myenv
Alternatively, if you configured the PATH and PATHEXT variables for
your Python installation:
c:\>python -m venv c:\path\to\myenv
The command, if run with -h, will show the available options:
usage: venv [-h] [--system-site-packages] [--symlinks | --copies] [--clear]
            [--upgrade] [--without-pip] [--prompt PROMPT] [--upgrade-deps]
            ENV_DIR [ENV_DIR ...]
Creates virtual Python environments in one or more target directories.
positional arguments:
  ENV_DIR               A directory to create the environment in.
optional arguments:
  -h, --help            show this help message and exit
  --system-site-packages
                        Give the virtual environment access to the system
                        site-packages dir.

````

## Errors and warnings

(none)
