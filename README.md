<!-- @format -->

# XAMPP Repo Switcher

A professional utility for managing and switching between multiple XAMPP project repositories with ease.

## Overview

XAMPP Repo Switcher is a Python-based tool designed to streamline the workflow for developers working with multiple web projects in XAMPP. It automates the process of switching project directories, making it faster and less error-prone to change which repository is active in your local XAMPP environment.

## Features

- Quickly switch between different project repositories in XAMPP
- Simple command-line interface
- Automates directory management for XAMPP's document root
- Cross-platform support (Windows, macOS, Linux)

## Requirements

- Python 3.7 or higher
- XAMPP installed on your system

## Installation

1. Clone this repository:
   ```cmd
   git clone https://github.com/yourusername/xampp-repo-switcher.git
   ```
2. Navigate to the project directory:
   ```cmd
   cd xampp-repo-switcher
   ```
3. (Optional) Create a virtual environment:
   ```cmd
   python -m venv venv
   .\venv\Scripts\activate
   ```
4. Install dependencies (if any):
   ```cmd
   pip install -r requirements.txt
   ```

## Usage

Run the script from the command line:

```cmd
python repo_switcher.py
```

Follow the prompts to select the repository you want to activate in XAMPP.

## Configuration

- Ensure your XAMPP installation path and project repositories are correctly set in the script or configuration file.
- The tool will handle moving/symlinking the selected repository to the `htdocs` directory.

## Contributing

Contributions are welcome! Please open issues or submit pull requests for improvements and new features.

## License

This project is licensed under the MIT License.

## Author

Developed by stoll-bt.
