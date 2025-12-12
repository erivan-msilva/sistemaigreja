import sys, os

# Define o caminho do seu projeto
INTERP = os.path.join(os.getcwd(), 'venv', 'bin', 'python')
if os.path.exists(INTERP):
    os.execl(INTERP, INTERP, *sys.argv)

sys.path.append(os.getcwd())

# Importa o 'app' do seu arquivo principal. 
# Se seu arquivo principal for 'app.py', mantenha assim:
from app import app as application