import sys

if sys.version_info < (3, 10):
    sys.exit("Please install Python 3.10 or newer from python.org")
from dummies.app import main

main()
