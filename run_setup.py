import os
import sys
import shutil
import subprocess

def run_cmd(args):
    print(f"Running: {' '.join(args)}")
    try:
        subprocess.run(args, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error executing command: {e}")
        sys.exit(1)

def main():
    # 1. Determine correct python executable
    # If we are not in the virtual environment, try to use venvapp's python
    venv_python = os.path.join("venvapp", "Scripts", "python.exe")
    if not os.path.exists(venv_python):
        print("venvapp virtual environment not found in the current directory.")
        print("Please make sure you are running this script from the project root directory")
        print("and that 'venvapp' folder exists.")
        sys.exit(1)
    
    current_python = sys.executable
    if os.path.abspath(current_python) != os.path.abspath(venv_python):
        print(f"Relaunching setup script using virtual environment Python: {venv_python}")
        run_cmd([venv_python, __file__])
        return

    print("--- 1. Upgrading pip, setuptools, and wheel ---")
    run_cmd([sys.executable, "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"])

    print("\n--- 2. Installing requirements from App/requirements.txt ---")
    # We will try installing normally first
    try:
        run_cmd([sys.executable, "-m", "pip", "install", "-r", os.path.join("App", "requirements.txt")])
    except SystemExit:
        print("\n[Warning] Normal installation failed. This is likely due to package version incompatibilities with Python 3.14.")
        print("Attempting to install with upgraded/unpinned package versions...")
        
        # If normal install fails, try installing newer versions of core packages
        packages_to_install = [
            "streamlit", "pandas", "pymysql", "plotly", "geopy", 
            "streamlit-tags", "pillow", "nltk", "pyresparser", "pdfminer.six", "cryptography"
        ]
        print(f"Installing compatible versions of: {', '.join(packages_to_install)}")
        run_cmd([sys.executable, "-m", "pip", "install", "--upgrade"] + packages_to_install)

    print("\n--- 3. Downloading spaCy English model ---")
    run_cmd([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])

    print("\n--- 4. Replacing pyresparser/resume_parser.py in site-packages ---")
    # Find pyresparser in site-packages
    site_packages = os.path.join("venvapp", "Lib", "site-packages")
    pyresparser_dir = os.path.join(site_packages, "pyresparser")
    if not os.path.exists(pyresparser_dir):
        print(f"Error: pyresparser directory not found at {pyresparser_dir}")
        print("Please check if the package installation was successful.")
        sys.exit(1)
        
    src_file = os.path.join("pyresparser", "resume_parser.py")
    dest_file = os.path.join(pyresparser_dir, "resume_parser.py")
    
    print(f"Copying {src_file} to {dest_file}...")
    shutil.copy(src_file, dest_file)
    print("Successfully replaced resume_parser.py!")

    print("\n--- 5. Database Setup ---")
    print("The app requires a MySQL database named 'cv' and connection settings in App/App.py.")
    print("Please make sure your MySQL server is running locally.")
    
    # Try connecting and creating database
    try:
        import pymysql
        print("\nChecking MySQL connection...")
        mysql_host = "localhost"
        mysql_user = input("Enter your MySQL username (default: root): ").strip() or "root"
        mysql_password = input("Enter your MySQL password (default: empty): ").strip()
        
        # Connect to MySQL server (without selecting DB)
        conn = pymysql.connect(host=mysql_host, user=mysql_user, password=mysql_password)
        with conn.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS cv;")
        conn.close()
        print("Database 'cv' checked/created successfully!")
        
        # Let's check if the credentials in App/App.py match.
        # If not, let's update App/App.py automatically for them!
        app_py_path = os.path.join("App", "App.py")
        if os.path.exists(app_py_path):
            with open(app_py_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Use updated connection lines
            old_conn_line = "connection = pymysql.connect(host='localhost',user='root',password='root@MySQL4admin')"
            new_conn_line = f"connection = pymysql.connect(host='{mysql_host}',user='{mysql_user}',password='{mysql_password}')"
            
            if old_conn_line in content:
                content = content.replace(old_conn_line, new_conn_line)
                with open(app_py_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"Updated MySQL credentials in {app_py_path} successfully!")
            else:
                # If they have already changed it or the line differs slightly, let the user know
                print(f"\n[Note] Could not automatically update MySQL credentials in {app_py_path}.")
                print(f"Please manually verify connection settings in {app_py_path}.")
    except Exception as e:
        print(f"\nCould not connect to MySQL to create the database: {e}")
        print("Please manually create a database named 'cv' in your MySQL instance and update the connection credentials in App/App.py.")

    print("\n--- Setup Complete! ---")
    print("To run the application, run the following commands in your command prompt/terminal:")
    print("1. Activate the virtual environment:")
    print("   .\\venvapp\\Scripts\\activate")
    print("2. Run the Streamlit application:")
    print("   cd App")
    print("   streamlit run App.py")
    print("\nEnjoy using the AI Resume Analyzer!")

if __name__ == "__main__":
    main()
