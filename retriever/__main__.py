from .cli import main

if __name__ == "__main__":  # an extraction worker re-imports the main module: it must not start the program
    main()
