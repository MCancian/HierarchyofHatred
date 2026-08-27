import os

def save_summary_to_file(summary, filename, folder='tables'):
    """
    Save a statsmodels summary to a markdown file.
    If the file exists, it is overwritten.
    """
    # Ensure the folder exists
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_dir = os.path.join(base_dir, folder)
    os.makedirs(target_dir, exist_ok=True)
    
    filepath = os.path.join(target_dir, filename)
    
    with open(filepath, 'w') as f:
        f.write(summary.as_text())
    
    print(f"Saved table to {filepath}")

def save_dataframe_to_markdown(df, filename, folder='tables'):
    """
    Save a pandas DataFrame to a markdown file.
    If the file exists, it is overwritten.
    """
    # Ensure the folder exists
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_dir = os.path.join(base_dir, folder)
    os.makedirs(target_dir, exist_ok=True)
    
    filepath = os.path.join(target_dir, filename)
    
    with open(filepath, 'w') as f:
        f.write(df.to_markdown(index=False))
    
    print(f"Saved table to {filepath}")

def save_markdown_to_file(markdown_content, filename, folder='tables'):
    """
    Save a markdown string to a file.
    If the file exists, it is overwritten.
    """
    # Ensure the folder exists
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_dir = os.path.join(base_dir, folder)
    os.makedirs(target_dir, exist_ok=True)
    
    filepath = os.path.join(target_dir, filename)
    
    with open(filepath, 'w') as f:
        f.write(markdown_content)
    
    print(f"Saved table to {filepath}")
