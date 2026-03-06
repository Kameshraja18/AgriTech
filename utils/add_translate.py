import os

replacement = '''<div id="google_translate_element"></div>
<script src="translate.js"></script>'''

count = 0
files = [f for f in os.listdir('.') if f.endswith('.html')]

for file in files:
    try:
        with open(file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'google_translate_element' in content:
            continue
            
        # Try inserting in order of preference
        if 'class="header-buttons">' in content:
            new_content = content.replace('class="header-buttons">', 'class="header-buttons">\n          ' + replacement)
        elif 'class="nav-buttons">' in content:
            new_content = content.replace('class="nav-buttons">', 'class="nav-buttons">\n          ' + replacement)
        elif 'class="menu">' in content:
             new_content = content.replace('class="menu">', 'class="menu">\n          ' + replacement)
        else:
            continue
            
        with open(file, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Added Translate to {file}")
        count += 1
            
    except Exception as e:
        print(f"Skipping {file}: {e}")

print(f"Total updated: {count}")
