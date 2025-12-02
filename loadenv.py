# because PYTHON has decided imports MUST be first so this is now imported first in runall.py

from dotenv import load_dotenv, dotenv_values
load_dotenv('.env')

print("DUMPING ENV")
print(dotenv_values())