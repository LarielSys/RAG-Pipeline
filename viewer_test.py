"""
PDF Viewer Test Script
Demonstrates how to use the show_page() and show_figure() functions

Run this after the GUI is initialized to test the popup functions
"""

# Example usage (these are callable functions, not button actions):

# 1. Show a specific page
# app.show_page(5)  # Opens page 5 in a popup window

# 2. Show a figure by reference
# app.show_figure("4-2")  # Opens page 4 (figure 4-2 location)

# 3. Show a specific extracted image
# app.show_figure("extracted_images/page_10_img_0.png")

# 4. Show multiple pages at once
# app.show_page(1)
# app.show_page(5)
# app.show_page(10)

# To use in the GUI Python console or from code:
# After initialization completes, you can call:
#   gui_instance.show_page(page_number)
#   gui_instance.show_figure(figure_reference)

print("""
PDF Viewer Functions Available:

1. show_page(page_number)
   - Opens a specific PDF page in a popup window
   - Example: show_page(5)
   
2. show_figure(figure_reference)
   - Opens a figure/image in a popup window
   - Can accept:
     * Page number (int): show_figure(5)
     * Figure name (str): show_figure("4-2")
     * Image path (str): show_figure("extracted_images/page_5_img_0.png")

These are PROGRAMMATIC functions (not GUI buttons).
They can be called from code, Python console, or integrated into RAG responses.
""")
