import os

# HTML fragment to inject (Logo Image instead of Text)
new_brand_html = '''<a href="/" class="brand-link" style="display: flex; align-items: center; text-decoration: none; gap: 10px;">
    <img src="images/logo_new.png" alt="Farm Sage" class="site-logo">
    <!-- Removed text as logo contains text -->
</a>'''

# Pattern to search for: <div class="brand"> ... </div> or similar
# We'll look for the specific block being used
target_pattern = '<div class="brand">'

def update_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if already updated (basic check)
        if 'class="site-logo"' in content and '<div class="brand">' not in content:
            return False

        # Attempt to find and replace the brand div
        if '<div class="brand">' in content:
            # Simple string replacement for the specific block structure seen previously
            # We need to be careful not to break the layout if the structure varies
            # So we will use a regex to replace the content inside .brand or replace the whole div
            import re
            # Regex to match <div class="brand">...</div> content nicely
            # Assuming it ends with </div> and contains "Farm Sage"
            brand_regex = re.compile(r'<div class="brand">\s*<a href="[^"]+" class="logo serif">Farm Sage</a>\s*</div>', re.DOTALL)
            
            if brand_regex.search(content):
                new_content = brand_regex.sub(f'<div class="brand">{new_brand_html}</div>', content)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"Updated {filepath}")
                return True
        return False
    except Exception as e:
        print(f"Error in {filepath}: {e}")
        return False

# Main
count = 0
for f in os.listdir('.'):
    if f.endswith('.html'):
        if update_file(f):
            count += 1
print(f"Total updated: {count}")
