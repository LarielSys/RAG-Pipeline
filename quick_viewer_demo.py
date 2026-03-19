"""
Quick Access Script for PDF Viewer Functions

After the GUI is running and initialized, you can use this script
to quickly test the show_page and show_figure functions.

Method 1: Import in Python console
----------------------------------
from gui import gui_app
gui_app.show_page(5)
gui_app.show_figure("4-2")

Method 2: Direct testing
------------------------
Run gui.py, then in a Python console:
>>> import gui
>>> gui.gui_app.show_page(1)   # Opens page 1
>>> gui.gui_app.show_figure(5) # Opens page 5

"""

# Example function to demonstrate usage
def demo_viewer_functions():
    """
    Demonstrates all viewer function capabilities
    Note: GUI must be running and initialized first!
    """
    try:
        from gui import gui_app
        
        print("Testing PDF Viewer Functions...")
        print("-" * 50)
        
        # Test 1: Show a single page
        print("\n1. Opening page 1...")
        gui_app.show_page(1)
        
        # Test 2: Show multiple pages
        print("2. Opening pages 5, 10, and 15...")
        gui_app.show_page(5)
        gui_app.show_page(10)
        gui_app.show_page(15)
        
        # Test 3: Show figures by reference
        print("3. Opening figure references...")
        gui_app.show_figure("4-2")  # Figure 4-2
        gui_app.show_figure("3-1")  # Figure 3-1
        
        print("\n✓ All tests completed!")
        print("Check for popup windows with PDF pages and figures.")
        
    except ImportError:
        print("Error: GUI not running or not imported yet.")
        print("Please run gui.py first, then try again.")
    except AttributeError:
        print("Error: GUI app not initialized yet.")
        print("Click 'Initialize RAG System' button first.")


if __name__ == "__main__":
    print(__doc__)
    print("\nTo run demo, ensure GUI is running and initialized, then:")
    print(">>> from quick_viewer_demo import demo_viewer_functions")
    print(">>> demo_viewer_functions()")
