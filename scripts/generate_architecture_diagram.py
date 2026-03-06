"""
Generates a simple architecture diagram as PNG and saves to assets/architecture.png
"""
import os
import matplotlib.pyplot as plt

os.makedirs('assets', exist_ok=True)

fig, ax = plt.subplots(figsize=(10,6))
ax.axis('off')

# Boxes coordinates and labels
boxes = [
    ((0.1, 0.7), 'Mobile / Web Clients'),
    ((0.1, 0.4), 'API Gateway / Auth'),
    ((0.4, 0.7), 'Recommendation Service\nDisease Detection\nYield Prediction'),
    ((0.7, 0.7), 'Databases\n(Postgres, Object Storage)'),
    ((0.4, 0.3), 'External Data\n(Weather, Satellite, Markets)'),
    ((0.7, 0.3), 'Model Store &\nMonitoring')
]

for (x,y), label in boxes:
    ax.add_patch(plt.Rectangle((x, y), 0.2, 0.15, fill=True, edgecolor='black', facecolor='#cfe2f3'))
    ax.text(x+0.1, y+0.075, label, ha='center', va='center', fontsize=10)

# arrows
ax.annotate('', xy=(0.3, 0.775), xytext=(0.4, 0.85), arrowprops=dict(arrowstyle='->', lw=1.5))
ax.annotate('', xy=(0.3, 0.45), xytext=(0.4, 0.55), arrowprops=dict(arrowstyle='->', lw=1.5))
ax.annotate('', xy=(0.6, 0.775), xytext=(0.7, 0.85), arrowprops=dict(arrowstyle='->', lw=1.5))
ax.annotate('', xy=(0.6, 0.425), xytext=(0.7, 0.55), arrowprops=dict(arrowstyle='->', lw=1.5))
ax.annotate('', xy=(0.55, 0.5), xytext=(0.45, 0.45), arrowprops=dict(arrowstyle='->', lw=1.5))

plt.suptitle('Farm Sage — High-level Architecture', fontsize=14)
plt.savefig('assets/architecture.png', bbox_inches='tight', dpi=150)
print('Saved assets/architecture.png')
