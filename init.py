# because PYTHON has decided imports MUST be first so this is now imported first in runall.py

import os
from dotenv import load_dotenv, dotenv_values

if not os.environ["GITHUB_CLIENT_ID"]:
	load_dotenv('.env')
	print("DUMPING ENV")
	print(dotenv_values())
  
if not os.environ["GITHUB_CLIENT_ID"]:
	print("failed to load ENV!")