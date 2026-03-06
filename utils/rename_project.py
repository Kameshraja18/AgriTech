import os
import re

def update_file_content(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Replace simple text "Farm Sage" -> "Farm Sage"
        # We use strict casing to avoid messing up lowercase urls/vars if any
        content = content.replace("Farm Sage", "Farm Sage")
        content = content.replace("Farm Sage", "Farm Sage")
        
        # Specific fix for title tags to ensure they are clean
        # e.g. <title>Farm Sage Dashboard</title> -> <title>Farm Sage Dashboard</title>
        
        # Write back if changed
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Updated {filepath}")
            return True
        return False
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

count = 0
for root, dirs, files in os.walk('.'):
    # Skip .git, .gemini, etc
    if '.git' in root or '.gemini' in root:
        continue
        
    for file in files:
        if file.endswith('.html') or file.endswith('.py') or file.endswith('.js') or file.endswith('.json'):
            if update_file_content(os.path.join(root, file)):
                count += 1

print(f"Total files updated: {count}")
