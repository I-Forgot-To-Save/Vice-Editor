"""Double-click this file to start Vice Save Editor without a console window (.pyw files run with pythonw)."""
import os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE); sys.path.insert(0, HERE)
runpy.run_path(os.path.join(HERE, 'app.py'), run_name='__main__')
